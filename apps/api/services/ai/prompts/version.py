"""
PromptVersion — Phase 6A.

Semantic versioning for prompt definitions with full comparison support.
Used by PromptRegistry to resolve "latest" version queries.
"""

from __future__ import annotations

from dataclasses import dataclass
from functools import total_ordering


@total_ordering
@dataclass(frozen=True)
class PromptVersion:
    """
    Immutable semantic version for a prompt definition.

    Supports full ordering via @total_ordering so registries can sort versions:
      PromptVersion(1, 2, 0) > PromptVersion(1, 1, 9)

    Usage::

        v = PromptVersion.parse("1.2.0")
        str(v)          # "1.2.0"
        v.major         # 1
        v.minor         # 2
        v.patch         # 0
    """
    major: int
    minor: int
    patch: int

    def __post_init__(self) -> None:
        if self.major < 0 or self.minor < 0 or self.patch < 0:
            raise ValueError(
                f"Version components must be non-negative; "
                f"got {self.major}.{self.minor}.{self.patch}."
            )

    @classmethod
    def parse(cls, version_string: str) -> "PromptVersion":
        """
        Parse a version string in "MAJOR.MINOR.PATCH" format.

        Raises ValueError for malformed strings.
        """
        parts = version_string.strip().split(".")
        if len(parts) != 3:
            raise ValueError(
                f"Invalid version string {version_string!r}. "
                "Expected 'MAJOR.MINOR.PATCH' format."
            )
        try:
            return cls(major=int(parts[0]), minor=int(parts[1]), patch=int(parts[2]))
        except ValueError as exc:
            raise ValueError(
                f"Invalid version string {version_string!r}: {exc}"
            ) from exc

    def __str__(self) -> str:
        return f"{self.major}.{self.minor}.{self.patch}"

    def __repr__(self) -> str:
        return f"PromptVersion({self.major}, {self.minor}, {self.patch})"

    def __lt__(self, other: object) -> bool:
        if not isinstance(other, PromptVersion):
            return NotImplemented
        return (self.major, self.minor, self.patch) < (other.major, other.minor, other.patch)

    def __eq__(self, other: object) -> bool:
        if not isinstance(other, PromptVersion):
            return NotImplemented
        return (self.major, self.minor, self.patch) == (other.major, other.minor, other.patch)

    def __hash__(self) -> int:
        return hash((self.major, self.minor, self.patch))

    def is_compatible_with(self, other: "PromptVersion") -> bool:
        """
        True if this version is backward-compatible with `other`.

        Same major version = compatible (semver convention).
        """
        return self.major == other.major
