"""
PromptRenderer — Phase 6A.

Loads Jinja2 templates from the filesystem and renders them with
a provided context dict. Uses StrictUndefined so typos in variable
names fail immediately with a clear error.

Responsibilities:
  - Load templates by filename from a configured directory.
  - Render a template with a given context dict.
  - Validate context before rendering (dry-run).
  - Enumerate required variables from the template AST.

Custom exceptions:
  TemplateNotFoundError  — the .j2 file does not exist.
  TemplateRenderError    — rendering failed (missing variable, syntax error).
"""

from __future__ import annotations

import re
from pathlib import Path
from typing import Any

import structlog

logger = structlog.get_logger(__name__)

# Default template directory relative to this file's location.
_DEFAULT_TEMPLATES_DIR = Path(__file__).parent / "templates"


class TemplateNotFoundError(Exception):
    """Raised when the requested .j2 template file cannot be located."""

    def __init__(self, template_name: str, templates_dir: Path) -> None:
        self.template_name = template_name
        self.templates_dir = templates_dir
        super().__init__(
            f"Template {template_name!r} not found in {templates_dir!s}."
        )


class TemplateRenderError(Exception):
    """Raised when Jinja2 rendering fails (undefined variable, syntax error, etc.)."""

    def __init__(
        self,
        template_name: str,
        reason: str,
        *,
        missing_variables: list[str] | None = None,
    ) -> None:
        self.template_name = template_name
        self.reason = reason
        self.missing_variables = missing_variables or []
        super().__init__(
            f"Failed to render template {template_name!r}: {reason}"
        )


class PromptRenderer:
    """
    Jinja2-based prompt template renderer.

    Parameters
    ----------
    templates_dir : Path | str | None
        Directory containing .j2 template files.
        Defaults to the ``templates/`` subdirectory next to this module.

    Usage::

        renderer = PromptRenderer()
        rendered = renderer.render("trip_analysis.j2", {"origin_city": "Mumbai", ...})
        missing  = renderer.validate_context("trip_analysis.j2", partial_ctx)
        required = renderer.get_required_variables("trip_analysis.j2")
    """

    def __init__(self, templates_dir: Path | str | None = None) -> None:
        self._templates_dir = Path(templates_dir) if templates_dir else _DEFAULT_TEMPLATES_DIR
        self._env = self._build_env()

    def _build_env(self):  # type: ignore[return]
        """Build and return the configured Jinja2 Environment."""
        try:
            from jinja2 import Environment, FileSystemLoader, StrictUndefined
        except ImportError as exc:
            raise ImportError(
                "jinja2 is required. Run: pip install jinja2"
            ) from exc

        return Environment(
            loader=FileSystemLoader(str(self._templates_dir)),
            undefined=StrictUndefined,
            trim_blocks=True,
            lstrip_blocks=True,
            keep_trailing_newline=True,
            autoescape=False,  # prompts are not HTML
        )

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def render(self, template_name: str, context: dict[str, Any]) -> str:
        """
        Render `template_name` with `context`.

        Parameters
        ----------
        template_name
            Filename of the template (e.g., "trip_analysis.j2").
        context
            Variables to inject into the template.

        Returns
        -------
        str
            The rendered prompt string.

        Raises
        ------
        TemplateNotFoundError
            Template file does not exist.
        TemplateRenderError
            A required variable is missing or a Jinja2 syntax error occurred.
        """
        template = self._load_template(template_name)

        try:
            rendered = template.render(**context)
        except Exception as exc:
            exc_name = type(exc).__name__
            if "Undefined" in exc_name or "UndefinedError" in exc_name:
                # Extract missing variable name from the Jinja2 error message
                missing = self._extract_undefined_variable(str(exc))
                raise TemplateRenderError(
                    template_name,
                    f"Missing required variable: {missing}",
                    missing_variables=[missing] if missing else [],
                ) from exc
            raise TemplateRenderError(
                template_name,
                f"Rendering error ({exc_name}): {exc}",
            ) from exc

        logger.debug(
            "prompt_rendered",
            template=template_name,
            context_keys=list(context.keys()),
            length=len(rendered),
        )
        return rendered

    def validate_context(
        self,
        template_name: str,
        context: dict[str, Any],
    ) -> list[str]:
        """
        Check which required variables are missing from `context`.

        Does NOT raise — returns a list of missing variable names instead.
        An empty list means the context is complete.

        Parameters
        ----------
        template_name
            Filename of the template.
        context
            The context dict to check.

        Returns
        -------
        list[str]
            Names of variables referenced in the template but absent from context.
        """
        required = self.get_required_variables(template_name)
        return [k for k in required if k not in context]

    def get_required_variables(self, template_name: str) -> set[str]:
        """
        Return the set of undeclared variables referenced in the template.

        Uses Jinja2's ``Environment.parse()`` + ``jinja2.meta.find_undeclared_variables()``
        to find variables that are not defined within the template itself (i.e.,
        those that must be provided by the caller).

        Note: Variables inside ``{% if %}`` blocks are included in the result.
        Only variables set by ``{% set %}`` inside the template are excluded.

        Raises
        ------
        TemplateNotFoundError
            Template file does not exist.
        """
        try:
            from jinja2 import meta as jinja_meta
            source = self._env.loader.get_source(self._env, template_name)[0]
            ast = self._env.parse(source)
            return jinja_meta.find_undeclared_variables(ast)
        except TemplateNotFoundError:
            raise
        except Exception as exc:
            exc_name = type(exc).__name__
            if "TemplateNotFound" in exc_name:
                raise TemplateNotFoundError(template_name, self._templates_dir) from exc
            # Fall back to regex if jinja2.meta is unavailable or parse fails
            return self._regex_extract_variables(template_name)

    def list_templates(self) -> list[str]:
        """Return all .j2 filenames available in the templates directory."""
        return [
            p.name
            for p in self._templates_dir.iterdir()
            if p.suffix == ".j2" and p.is_file()
        ]

    @property
    def templates_dir(self) -> Path:
        return self._templates_dir

    # ------------------------------------------------------------------
    # Private helpers
    # ------------------------------------------------------------------

    def _load_template(self, template_name: str):  # type: ignore[return]
        """
        Load a Jinja2 Template object.

        Raises
        ------
        TemplateNotFoundError
            Template file does not exist.
        TemplateRenderError
            Template exists but contains syntax or assertion errors
            (e.g. TemplateSyntaxError, TemplateAssertionError).
        """
        try:
            return self._env.get_template(template_name)
        except Exception as exc:
            exc_name = type(exc).__name__
            if "TemplateNotFound" in exc_name:
                raise TemplateNotFoundError(template_name, self._templates_dir) from exc
            # Jinja2 compile-time errors (TemplateSyntaxError, TemplateAssertionError, …)
            # must not escape unwrapped — convert them to TemplateRenderError.
            raise TemplateRenderError(
                template_name,
                f"Template load error ({exc_name}): {exc}",
            ) from exc

    @staticmethod
    def _extract_undefined_variable(error_message: str) -> str:
        """Extract the variable name from a Jinja2 UndefinedError message."""
        # Messages look like: "'variable_name' is undefined"
        match = re.search(r"'([^']+)' is undefined", error_message)
        return match.group(1) if match else error_message

    def _regex_extract_variables(self, template_name: str) -> set[str]:
        """Fallback variable extraction using regex on the raw template source."""
        try:
            source = self._env.loader.get_source(self._env, template_name)[0]
        except Exception:
            return set()
        # Find {{ var }} and {{ var.attr }} patterns; capture the root name.
        matches = re.findall(r"\{\{\s*([a-zA-Z_]\w*)", source)
        return set(matches)
