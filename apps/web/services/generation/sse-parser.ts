/**
 * SSE Parser — Phase 9H-B.
 *
 * Pure function parser for Server-Sent Events (SSE) streams.
 *
 * Responsibilities:
 *   - Accept raw text chunks from a fetch() ReadableStream
 *   - Reconstruct partial SSE events across chunk boundaries
 *   - Split complete events from the buffer
 *   - Parse SSE fields: event:, data:, id:, retry:
 *   - Parse JSON payloads into typed ItineraryChunk objects
 *   - Recover gracefully from malformed chunks (log, skip, continue)
 *
 * Backend wire format (proven from schemas/streaming.py):
 *   event: message\ndata: {"type":"status","message":"...","step":1,"total_steps":10}\n\n
 *
 * All events use `event: message` as the event name.
 * The `type` field inside `data` is the discriminant.
 *
 * Zero side effects — this module never touches the DOM, React, or stores.
 * Import only from @/lib/types (shared-types barrel).
 */

import type { ItineraryChunk } from "@/lib/types";

// ---------------------------------------------------------------------------
// Parsed SSE event (raw fields, before JSON decode)
// ---------------------------------------------------------------------------

export interface RawSSEEvent {
  /** SSE event name from `event:` field. Backend always sends "message". */
  event: string;
  /** Raw JSON string from `data:` field. */
  data: string;
  /** Optional event ID from `id:` field. */
  id?: string;
  /** Optional retry interval in ms from `retry:` field. */
  retry?: number;
}

// ---------------------------------------------------------------------------
// Parser result — what the parser returns for each decoded event
// ---------------------------------------------------------------------------

export type ParseResult =
  | { ok: true; chunk: ItineraryChunk }
  | { ok: false; error: string; rawData: string };

// ---------------------------------------------------------------------------
// SSEParser class
// ---------------------------------------------------------------------------

/**
 * Stateful SSE parser that processes a ReadableStream of raw text chunks.
 *
 * Usage:
 *   const parser = new SSEParser();
 *   // For each raw text piece received from fetch():
 *   const results = parser.push(rawText);
 *   for (const result of results) {
 *     if (result.ok) {
 *       // handle result.chunk (ItineraryChunk)
 *     }
 *   }
 *   // When stream ends:
 *   parser.flush(); // process any remaining buffer
 */
export class SSEParser {
  /**
   * Incomplete buffer — holds text that hasn't formed a complete SSE event yet.
   * An SSE event is terminated by a blank line (\n\n or \r\n\r\n).
   */
  private _buffer = "";

  /**
   * Push a new raw text chunk into the parser.
   *
   * Returns zero or more ParseResult objects — one per complete SSE event
   * found in the accumulated buffer.
   *
   * @param rawText - A raw text chunk from the fetch ReadableStream decoder.
   */
  push(rawText: string): ParseResult[] {
    this._buffer += rawText;
    return this._drainBuffer();
  }

  /**
   * Flush any remaining data in the buffer (call when stream ends).
   * If the stream ended cleanly, this should be empty.
   */
  flush(): ParseResult[] {
    if (!this._buffer.trim()) {
      this._buffer = "";
      return [];
    }
    // Attempt to parse remaining buffer as a single event (no trailing \n\n)
    const results = this._parseEvent(this._buffer);
    this._buffer = "";
    return results;
  }

  /**
   * Reset internal buffer. Call before reuse or after abort.
   */
  reset(): void {
    this._buffer = "";
  }

  // ---------------------------------------------------------------------------
  // Private implementation
  // ---------------------------------------------------------------------------

  /**
   * Drain completed SSE events from the buffer.
   * SSE events are separated by blank lines (\n\n).
   * Both \n\n and \r\n\r\n are valid terminators per spec.
   */
  private _drainBuffer(): ParseResult[] {
    const results: ParseResult[] = [];

    // Split on double newline (SSE event separator)
    // Using a regex that handles \n\n, \r\n\r\n, and \r\r
    const eventPattern = /\r?\n\r?\n/;

    let match: RegExpExecArray | null;
    while ((match = eventPattern.exec(this._buffer)) !== null) {
      const eventText = this._buffer.slice(0, match.index);
      this._buffer = this._buffer.slice(match.index + match[0].length);

      if (eventText.trim()) {
        results.push(...this._parseEvent(eventText));
      }
    }

    return results;
  }

  /**
   * Parse a single SSE event block (all lines up to but not including the
   * blank-line terminator) into a ParseResult.
   *
   * Supports fields: event, data, id, retry.
   * Unknown fields are silently ignored (per SSE spec).
   * Multi-line `data:` fields are concatenated with \n.
   */
  private _parseEvent(eventText: string): ParseResult[] {
    const raw = this._parseRawEvent(eventText);

    // Ignore comment-only or empty events (e.g., keepalive comments: ": ping\n\n")
    if (!raw.data) return [];

    return [this._decodeChunk(raw)];
  }

  /**
   * Parse SSE field lines from raw event text into a RawSSEEvent.
   *
   * Per SSE spec:
   *   - Lines starting with ":" are comments — ignored.
   *   - Field name is text before the first ":".
   *   - Field value is text after ": " (one optional space).
   *   - If a line has no ":", the entire line is the field name with empty value.
   *   - Multiple `data:` lines are joined with "\n".
   */
  private _parseRawEvent(eventText: string): RawSSEEvent {
    const lines = eventText.split(/\r?\n/);
    let event = "message"; // Default event name per SSE spec
    const dataParts: string[] = [];
    let id: string | undefined;
    let retry: number | undefined;

    for (const line of lines) {
      // Comment line — skip
      if (line.startsWith(":")) continue;

      const colonIndex = line.indexOf(":");
      if (colonIndex === -1) {
        // Line with no colon: field name is whole line, value is empty string
        // Per spec: field name = line, value = ""
        // We only handle known empty-value fields (none in practice here)
        continue;
      }

      const fieldName = line.slice(0, colonIndex);
      // If next char after colon is a space, skip it (per spec)
      const fieldValue =
        line[colonIndex + 1] === " "
          ? line.slice(colonIndex + 2)
          : line.slice(colonIndex + 1);

      switch (fieldName) {
        case "event":
          event = fieldValue;
          break;
        case "data":
          dataParts.push(fieldValue);
          break;
        case "id":
          id = fieldValue;
          break;
        case "retry": {
          const ms = parseInt(fieldValue, 10);
          if (!isNaN(ms)) retry = ms;
          break;
        }
        // Unknown fields: silently ignored per SSE spec
      }
    }

    return {
      event,
      data: dataParts.join("\n"),
      id,
      retry,
    };
  }

  /**
   * Decode a RawSSEEvent's data field as JSON into an ItineraryChunk.
   *
   * Returns ParseResult:
   *   - { ok: true, chunk } on success
   *   - { ok: false, error, rawData } on JSON parse error or unknown type
   *
   * Unknown chunk types produce an error result but do NOT throw —
   * the stream continues processing subsequent events.
   */
  private _decodeChunk(raw: RawSSEEvent): ParseResult {
    const rawData = raw.data;

    let parsed: unknown;
    try {
      parsed = JSON.parse(rawData);
    } catch {
      return {
        ok: false,
        error: `SSE JSON parse error: ${rawData.slice(0, 100)}`,
        rawData,
      };
    }

    if (!isRecord(parsed)) {
      return {
        ok: false,
        error: "SSE event data is not a JSON object",
        rawData,
      };
    }

    const type = parsed["type"];
    if (typeof type !== "string") {
      return {
        ok: false,
        error: `SSE event missing 'type' field: ${rawData.slice(0, 100)}`,
        rawData,
      };
    }

    // Validate against known types (proven from backend schemas/streaming.py)
    const knownTypes = new Set([
      "status",
      "day",
      "explanation",
      "done",
      "error",
      "transport",
      "budget",
    ]);

    if (!knownTypes.has(type)) {
      return {
        ok: false,
        error: `Unknown SSE event type: "${type}"`,
        rawData,
      };
    }

    // Cast to ItineraryChunk via unknown — the discriminated union is exhaustive for known types
    return {
      ok: true,
      chunk: parsed as unknown as ItineraryChunk,
    };
  }
}

// ---------------------------------------------------------------------------
// Utility
// ---------------------------------------------------------------------------

/** Type guard: value is a non-null plain object. */
function isRecord(value: unknown): value is Record<string, unknown> {
  return typeof value === "object" && value !== null && !Array.isArray(value);
}

// ---------------------------------------------------------------------------
// Convenience factory
// ---------------------------------------------------------------------------

/**
 * Create a new SSEParser instance.
 * Use this factory so future singleton / pooling patterns can be introduced.
 */
export function createSSEParser(): SSEParser {
  return new SSEParser();
}
