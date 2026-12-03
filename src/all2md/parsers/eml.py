#  Copyright (c) 2025 Tom Villani, Ph.D.
#
# src/all2md/parsers/eml.py
"""Email (EML) to AST converter.

This module provides conversion from email messages to AST representation.
It replaces direct markdown string generation with structured AST building.

"""

from __future__ import annotations

import datetime
import re
from email import message_from_binary_file, message_from_bytes, policy
from email.header import decode_header
from email.message import EmailMessage, Message
from email.utils import getaddresses, parsedate_to_datetime
from io import BytesIO
from pathlib import Path
from typing import IO, Any
from urllib.parse import unquote

from all2md.api import to_markdown
from all2md.ast import (
    Document,
    Heading,
    LineBreak,
    Link,
    Node,
    Paragraph,
    Text,
    ThematicBreak,
)
from all2md.ast.utils import extract_text
from all2md.constants import DEFAULT_URL_WRAPPERS
from all2md.converter_metadata import ConverterMetadata
from all2md.exceptions import DependencyError, MalformedFileError, ParsingError, ValidationError
from all2md.options.eml import EmlOptions
from all2md.options.html import HtmlOptions
from all2md.options.markdown import MarkdownRendererOptions
from all2md.parsers.base import BaseParser
from all2md.progress import ProgressCallback
from all2md.utils.attachments import process_attachment
from all2md.utils.metadata import DocumentMetadata
from all2md.utils.parser_helpers import attachment_result_to_image_node


def _parse_date_with_fallback(msg: EmailMessage | Message) -> datetime.datetime | None:
    """Parse email date with fallback hierarchy: Date -> Sent -> Received.

    Parameters
    ----------
    msg : EmailMessage | Message
        Email message object containing date headers.

    Returns
    -------
    datetime.datetime | None
        Parsed datetime in UTC, or None if no valid date found.

    """
    # Try Date header first (most common)
    date_str = msg.get("Date")
    if date_str:
        parsed_date = _parse_date_safely(date_str)
        if parsed_date:
            return parsed_date

    # Fallback to Sent header
    sent_str = msg.get("Sent")
    if sent_str:
        parsed_date = _parse_date_safely(sent_str)
        if parsed_date:
            return parsed_date

    # Fallback to Received header (take the last/most recent one)
    received_headers = msg.get_all("Received")
    if received_headers:
        for received_str in reversed(received_headers):  # Most recent first
            # Extract date from Received header (format: "from ... ; date")
            if ";" in received_str:
                date_part = received_str.split(";")[-1].strip()
                parsed_date = _parse_date_safely(date_part)
                if parsed_date:
                    return parsed_date

    return None


def _parse_date_safely(date_str: str | None) -> datetime.datetime | None:
    """Safely parse a date string, returning None if parsing fails.

    Parameters
    ----------
    date_str : str | None
        Date string to parse.

    Returns
    -------
    datetime.datetime | None
        Parsed datetime in UTC, or None if parsing fails.

    """
    if not date_str:
        return None

    parsed: datetime.datetime | None = None
    # parsedate_to_datetime reads RFC 2822 dates but silently drops an AM/PM
    # marker ("1:00 PM" -> 01:00), so a 12-hour time goes to the loose parser.
    if not _AMPM_RE.search(date_str):
        try:
            parsed = parsedate_to_datetime(date_str)
        except (ValueError, TypeError, IndexError):
            parsed = None
    if parsed is None:
        parsed = parse_loose_date(date_str)
    if parsed is None:
        return None
    # Ensure timezone awareness - convert to UTC if no timezone
    if parsed.tzinfo is None:
        return parsed.replace(tzinfo=datetime.UTC)
    return parsed.astimezone(datetime.UTC)


_AMPM_RE = re.compile(r"\d\s*[AaPp]\.?\s?[Mm]\b\.?")

_MONTHS = {
    name: index
    for index, names in enumerate(
        [
            ("jan", "january"),
            ("feb", "february"),
            ("mar", "march"),
            ("apr", "april"),
            ("may",),
            ("jun", "june"),
            ("jul", "july"),
            ("aug", "august"),
            ("sep", "sept", "september"),
            ("oct", "october"),
            ("nov", "november"),
            ("dec", "december"),
        ],
        start=1,
    )
    for name in names
}

_WEEKDAYS = {
    "mon", "monday", "tue", "tues", "tuesday", "wed", "wednesday", "thu", "thur", "thurs",
    "thursday", "fri", "friday", "sat", "saturday", "sun", "sunday",
}  # fmt: skip

# The dates mail clients write into quoted headers and "On <date>, <name> wrote:"
# lines: "Monday, November 30, 2026 4:52 PM", "Mon, Nov 30, 2026 at 4:50 PM",
# "Nov 23, 2026, at 18:18", "Sat, 21 Nov 2026 14:02:03 +0000", "2026-11-30 16:50".
_LOOSE_DATE_RE = re.compile(
    r"""^\s*
    (?:(?P<wd>[A-Za-z]{3,9})\.?,?\s+)?
    (?:
        (?P<mon1>[A-Za-z]{3,9})\.?\s+(?P<day1>\d{1,2})(?:st|nd|rd|th)?,?\s+(?P<year1>\d{4})
      | (?P<day2>\d{1,2})\.?\s+(?P<mon2>[A-Za-z]{3,9})\.?,?\s+(?P<year2>\d{4})
      | (?P<year3>\d{4})-(?P<mon3>\d{1,2})-(?P<day3>\d{1,2})
    )
    (?:
        ,?\s*(?:at\s+)?
        (?P<hour>\d{1,2}):(?P<minute>\d{2})(?::(?P<second>\d{2}))?
        (?:\s*(?P<ampm>[AaPp])\.?\s?[Mm]\b\.?)?
        (?:\s*(?P<offset>[+-]\d{2}:?\d{2})|\s*(?P<utc>UTC|GMT|Z)\b|\s*[A-Z]{2,4}T\b)?
        (?:\s*\([^)]*\))?
    )?""",
    re.VERBOSE,
)


def _match_loose_date(text: str) -> tuple[datetime.datetime, int] | None:
    """Match a date at the start of ``text``; return it and where it ends."""
    match = _LOOSE_DATE_RE.match(text)
    if not match:
        return None
    weekday = match.group("wd")
    if weekday and weekday.lower() not in _WEEKDAYS:
        return None
    try:
        if match.group("year1"):
            month = _MONTHS.get(match.group("mon1").lower())
            day, year = int(match.group("day1")), int(match.group("year1"))
        elif match.group("year2"):
            month = _MONTHS.get(match.group("mon2").lower())
            day, year = int(match.group("day2")), int(match.group("year2"))
        else:
            month = int(match.group("mon3"))
            day, year = int(match.group("day3")), int(match.group("year3"))
        if not month:
            return None
        hour = int(match.group("hour") or 0)
        minute = int(match.group("minute") or 0)
        second = int(match.group("second") or 0)
        ampm = (match.group("ampm") or "").lower()
        if ampm == "p" and hour < 12:
            hour += 12
        elif ampm == "a" and hour == 12:
            hour = 0
        tzinfo: datetime.tzinfo | None = None
        if match.group("offset"):
            raw = match.group("offset").replace(":", "")
            sign = -1 if raw[0] == "-" else 1
            tzinfo = datetime.timezone(sign * datetime.timedelta(hours=int(raw[1:3]), minutes=int(raw[3:5])))
        elif match.group("utc"):
            tzinfo = datetime.UTC
        return datetime.datetime(year, month, day, hour, minute, second, tzinfo=tzinfo), match.end()
    except ValueError:
        return None


def parse_loose_date(date_str: str | None) -> datetime.datetime | None:
    """Parse a date as mail clients write it in quoted headers.

    Reads the forms that appear in ``Sent:`` lines and ``On <date>, <name>
    wrote:`` lines, which are not RFC 2822: full and short month names, an
    optional weekday, an optional ``at``, and a 12- or 24-hour time.

    Parameters
    ----------
    date_str : str | None
        The date text. Links a client inserted into it (``<https://...>``)
        are ignored.

    Returns
    -------
    datetime.datetime | None
        The date, timezone-aware only when the text gives an offset or UTC.
        A quoted header's time is the quoting client's local time with no
        zone, so it is returned naive rather than labeled UTC.

    """
    if not date_str:
        return None
    text = re.sub(r"<[^<>\s]+>", "", date_str)
    text = re.sub(r"\s+", " ", text).strip()
    result = _match_loose_date(text)
    return result[0] if result else None


def format_eml_date(dt: datetime.datetime | None, options: EmlOptions) -> str:
    """Format datetime according to EmlOptions configuration.

    Parameters
    ----------
    dt : datetime.datetime | None
        Datetime to format.
    options : EmlOptions
        Configuration options for date formatting.

    Returns
    -------
    str
        Formatted date string, or empty string if dt is None.

    """
    if dt is None:
        return ""

    if options.date_format_mode == "iso8601":
        return dt.isoformat()
    elif options.date_format_mode == "locale":
        # Use locale-aware formatting
        return dt.strftime("%c")
    else:  # strftime mode
        return dt.strftime(options.date_strftime_pattern)


def extract_message_content(message: EmailMessage | Message, options: EmlOptions) -> tuple[str, bool]:
    """Extract body content from an email message with enhanced multipart handling.

    Processes both simple and multipart email messages to extract readable
    content. For multipart messages, prefers text/plain content but can fall
    back to text/html (optionally HTML-to-Markdown converted) and then to RTF.

    Parameters
    ----------
    message : EmailMessage | Message
        Email message object from Python's email library to extract content from.
    options : EmlOptions
        Configuration options for content extraction and processing.

    Returns
    -------
    tuple[str, bool]
        ``(content, is_markdown)``. ``is_markdown`` is ``True`` when the content
        is already Markdown -- produced by converting an HTML or RTF body -- and
        so should be parsed back into rich AST nodes rather than treated as plain
        text. It is ``False`` for plain-text bodies and for raw (unconverted) HTML.

    Notes
    -----
    - For multipart/alternative: prefers text/plain, falls back to text/html, then RTF
    - For multipart/mixed: combines all text parts of the winning type
    - Optionally converts HTML to Markdown
    - Manages different character encodings with UTF-8 fallback
    - Uses error-safe decoding to handle malformed content

    """
    if not message.is_multipart():
        # Simple (single-part) message: the body may itself be RTF or HTML.
        content_type = message.get_content_type()
        if content_type in ("application/rtf", "text/rtf") and options.include_rtf_parts:
            markdown = convert_eml_rtf_to_markdown(message, options)
            return (markdown, True) if markdown.strip() else ("", False)
        if content_type == "text/html" and options.include_html_parts and options.convert_html_to_markdown:
            html = _extract_part_content(message, options)
            return (convert_eml_html_to_markdown(html, options), True) if html.strip() else ("", False)
        return _extract_part_content(message, options), False

    # Handle multipart messages with preference logic
    text_parts = []
    html_parts = []
    rtf_parts: list[str] = []

    for part in message.walk():
        # Skip the main multipart container
        if part.is_multipart():
            continue

        content_type = part.get_content_type()

        if content_type == "text/plain" and options.include_plain_parts:
            content = _extract_part_content(part, options)
            if content.strip():
                text_parts.append(content)
        elif content_type == "text/html" and options.include_html_parts:
            content = _extract_part_content(part, options)
            if content.strip():
                html_parts.append(content)
        elif content_type in ("application/rtf", "text/rtf") and options.include_rtf_parts:
            # RTF bodies (e.g. from libpst/readpst-converted Outlook messages)
            # are converted straight to Markdown -- raw RTF markup is not useful.
            markdown = convert_eml_rtf_to_markdown(part, options)
            if markdown.strip():
                rtf_parts.append(markdown)

    # Preference logic: text/plain, then HTML, then RTF as a final fallback.
    if text_parts:
        return "\n\n".join(text_parts), False
    elif html_parts:
        html_content = "\n\n".join(html_parts)
        if options.convert_html_to_markdown:
            return convert_eml_html_to_markdown(html_content, options), True
        # Raw HTML is left as-is (and rendered as escaped text downstream).
        return html_content, False
    elif rtf_parts:
        return "\n\n".join(rtf_parts), True
    else:
        return "", False


def _extract_part_content(part: EmailMessage | Message, options: EmlOptions) -> str:
    """Extract content from a single email part with proper encoding handling.

    Parameters
    ----------
    part : EmailMessage | Message
        Email part to extract content from.
    options : EmlOptions
        Configuration options for content extraction.

    Returns
    -------
    str
        Extracted text content with proper encoding.

    """
    try:
        # Get charset with fallback
        charset = part.get_content_charset() or "utf-8"

        # Get payload
        payload = part.get_payload(decode=True)

        if isinstance(payload, bytes):
            # Check for extremely large text payloads (protection against memory exhaustion)
            if len(payload) > options.max_asset_size_bytes:
                return f"[Content too large ({len(payload)} bytes) - truncated for security]"
            return payload.decode(charset, errors="replace")
        elif isinstance(payload, str):
            return payload
        else:
            return str(payload) if payload is not None else ""

    except (UnicodeDecodeError, LookupError):
        # Fallback for encoding issues
        try:
            if isinstance(payload, bytes):
                return payload.decode("utf-8", errors="replace")
            else:
                return str(payload) if payload is not None else ""
        except Exception:
            return ""


def eml_html_options(options: EmlOptions) -> HtmlOptions:
    """Return the HTML options matching an email's attachment and security settings."""
    return HtmlOptions(
        extract_title=False,
        convert_nbsp=False,
        strip_dangerous_elements=True,
        attachment_mode=options.attachment_mode,
        attachment_output_dir=options.attachment_output_dir,
        attachment_base_url=options.attachment_base_url,
        # Network security settings from EML options
        network=options.html_network,
    )


def convert_eml_html_to_markdown(html_content: str, options: EmlOptions) -> str:
    """Convert HTML content to Markdown.

    Parameters
    ----------
    html_content : str
        HTML content to convert.
    options : EmlOptions
        Configuration options for conversion.

    Returns
    -------
    str
        Converted Markdown content.

    """
    try:
        # Create MarkdownRendererOptions with default hash headings
        md_options = MarkdownRendererOptions(use_hash_headings=True)

        html_options = eml_html_options(options)

        # Convert HTML to Markdown

        return to_markdown(
            BytesIO(html_content.encode("utf-8")),
            source_format="html",
            parser_options=html_options,
            renderer_options=md_options,
        )

    except (ImportError, DependencyError):
        return html_content
    except Exception:
        # Conversion failed, return HTML as-is
        return html_content


def convert_eml_rtf_to_markdown(part: EmailMessage | Message, options: EmlOptions) -> str:
    """Convert an RTF email body part to Markdown.

    Decodes the part's payload to raw bytes and runs it through the RTF parser,
    rendering the result to Markdown. RTF bodies show up in emails exported from
    Outlook via libpst/readpst; unlike plain text or HTML they carry no useful
    representation as-is, so they are always converted rather than passed through.

    Parameters
    ----------
    part : EmailMessage | Message
        The RTF body part (``application/rtf`` or ``text/rtf``).
    options : EmlOptions
        Configuration options for conversion.

    Returns
    -------
    str
        Converted Markdown content, or an empty string when the part is empty or
        the optional RTF dependency is unavailable.

    """
    payload = part.get_payload(decode=True)
    if not isinstance(payload, (bytes, bytearray)):
        return ""
    if not payload:
        return ""
    if len(payload) > options.max_asset_size_bytes:
        return f"[Content too large ({len(payload)} bytes) - truncated for security]"

    try:
        md_options = MarkdownRendererOptions(use_hash_headings=True)
        return to_markdown(
            BytesIO(bytes(payload)),
            source_format="rtf",
            renderer_options=md_options,
        )
    except (ImportError, DependencyError):
        # Optional RTF dependency (pyth) not installed -- skip rather than crash.
        return ""
    except Exception:
        # Malformed RTF; drop the body rather than failing the whole email.
        return ""


def parse_single_message(msg: EmailMessage | Message, options: EmlOptions) -> dict[str, Any]:
    """Parse a single email message into a structured dictionary with enhanced processing.

    Extracts all relevant metadata and content from an email message object,
    including headers, dates, recipients, and message content. Handles date
    parsing with fallback hierarchy and advanced content extraction.

    Parameters
    ----------
    msg : EmailMessage | Message
        Email message object from Python's email library containing the
        message to parse.
    options : EmlOptions
        Configuration options for parsing and processing.

    Returns
    -------
    dict[str, Any]
        Dictionary containing parsed email data with keys:
        - 'from': sender email address (normalized if enabled)
        - 'to': recipient email address(es) (normalized if enabled)
        - 'cc': carbon copy recipients (if present and normalized if enabled)
        - 'bcc': blind carbon copy recipients (if present and normalized if enabled)
        - 'subject': email subject line
        - 'date': parsed datetime object in UTC (or None)
        - 'content': extracted text content
        - 'message_id': unique message identifier
        - 'in_reply_to': reference to replied message
        - 'references': message thread references
        - 'raw_headers': raw header values (if preserve_raw_headers enabled)

    Notes
    -----
    - Uses fallback date hierarchy: Date -> Sent -> Received
    - Converts dates to UTC timezone for consistency
    - Extracts content with multipart handling and HTML conversion
    - Preserves thread information through message IDs and references
    - Optionally normalizes headers and preserves raw values

    """
    # Extract and normalize headers
    headers = _extract_headers(msg, options)

    # Parse date with fallback hierarchy
    parsed_date = _parse_date_with_fallback(msg)

    # Extract content with enhanced multipart handling. ``content_is_markdown``
    # tracks whether the body was converted from HTML/RTF (and so should be
    # re-parsed into rich AST nodes rather than rendered as escaped plain text).
    content, content_is_markdown = extract_message_content(msg, options)

    result = {
        "from": headers.get("from", ""),
        "to": headers.get("to", ""),
        "subject": headers.get("subject", ""),
        "date": parsed_date,
        "content": content,
        "content_is_markdown": content_is_markdown,
        "message_id": headers.get("message_id", ""),
        "in_reply_to": headers.get("in_reply_to", ""),
        "references": headers.get("references", ""),
    }

    # Add CC and BCC if present
    if "cc" in headers:
        result["cc"] = headers["cc"]
    if "bcc" in headers:
        result["bcc"] = headers["bcc"]

    # Add raw headers if requested
    if options.preserve_raw_headers and "raw_headers" in headers:
        result["raw_headers"] = headers["raw_headers"]

    return result


def _extract_headers(msg: EmailMessage | Message, options: EmlOptions) -> dict[str, Any]:
    """Extract and normalize headers from an email message.

    Parameters
    ----------
    msg : EmailMessage | Message
        Email message object containing headers to extract.
    options : EmlOptions
        Configuration options for header processing.

    Returns
    -------
    dict[str, Any]
        Dictionary containing processed headers.

    """
    headers: dict[str, Any] = {}
    raw_headers: dict[str, str] = {}

    # Extract basic headers
    for header_name in ["from", "to", "cc", "bcc", "subject", "message-id", "in-reply-to", "references"]:
        header_value = msg.get(header_name)
        if header_value:
            raw_headers[header_name] = header_value
            if options.normalize_headers:
                headers[header_name.replace("-", "_")] = _normalize_header_value(header_value, header_name)
            else:
                headers[header_name.replace("-", "_")] = header_value

    # Handle address lists with proper parsing
    for address_header in ["from", "to", "cc", "bcc"]:
        header_key = address_header.replace("-", "_")
        if header_key in headers and headers[header_key]:
            headers[header_key] = _normalize_email_addresses(headers[header_key], options)

    if options.preserve_raw_headers:
        headers["raw_headers"] = raw_headers

    return headers


def _normalize_header_value(value: str, header_name: str) -> str:
    """Normalize a header value by cleaning whitespace and encoding.

    Parameters
    ----------
    value : str
        Header value to normalize.
    header_name : str
        Name of the header for context.

    Returns
    -------
    str
        Normalized header value.

    """
    if not value:
        return ""

    # Clean up whitespace
    normalized = re.sub(r"\s+", " ", value.strip())

    # Decode any encoded words
    try:
        decoded_parts = []
        for part, encoding in decode_header(normalized):
            if isinstance(part, bytes):
                decoded_parts.append(part.decode(encoding or "utf-8", errors="replace"))
            else:
                decoded_parts.append(part)
        return "".join(decoded_parts)
    except Exception:
        return normalized


def _normalize_email_addresses(addresses: str, options: EmlOptions) -> str:
    """Normalize email addresses using proper parsing.

    Parameters
    ----------
    addresses : str
        Address string to normalize.
    options : EmlOptions
        Configuration options for normalization.

    Returns
    -------
    str
        Normalized address string.

    """
    if not addresses or not options.normalize_headers:
        return addresses

    try:
        # Use email.utils.getaddresses for proper parsing
        parsed_addresses = getaddresses([addresses])
        normalized_addresses = []

        for name, email in parsed_addresses:
            if name and email and name.strip().lower() != email.lower():
                # Format as "Name <email@domain.com>"
                normalized_addresses.append(f"{name} <{email}>")
            elif email:
                # Just email address
                normalized_addresses.append(email)

        return ", ".join(normalized_addresses)
    except Exception:
        return addresses


def split_chain(content: str, options: EmlOptions) -> list[dict[str, Any]]:
    """Split a reply chain into its messages, in document order.

    A reply quotes the message before it below its own text, so a body reads
    newest first: the sender's own text, then each quoted message, every one
    introduced by a header block (``From:`` / ``Sent:`` / ``To:`` /
    ``Subject:``, as Outlook writes it) or an attribution line (``On <date>,
    <name> wrote:``, as Gmail and Apple Mail write it).

    Both are recognized only at the start of a line, after any ``>`` quote
    markers, and an attribution line may wrap over up to three lines. A
    separator line just before a boundary (``-----Original Message-----``,
    a row of underscores, ``---------- Forwarded message ---------``) is
    dropped rather than left at the end of the previous message.

    Gmail adds a hidden one-line preview of a message above its text, which
    plain-text bodies keep. A line that just repeats the text after it is
    dropped.

    Parameters
    ----------
    content : str
        Plain-text body of the outermost message.
    options : EmlOptions
        ``detect_reply_separators`` enables attribution lines (header blocks
        are always recognized); ``clean_quotes`` strips ``>`` markers from the
        returned content.

    Returns
    -------
    list[dict[str, Any]]
        One dictionary per message, newest first. The first is always the
        outermost message's own text and carries only ``content`` (its headers
        are the email's). Each quoted message carries ``content`` and, when
        its boundary gave them, ``from``, ``to``, ``cc``, ``subject``,
        ``date`` (a datetime, naive when the text gives no zone) and
        ``date_text`` (the date as written).

    """
    lines = content.split("\n")
    unquoted = [_QUOTE_MARKERS_RE.sub("", line) for line in lines]
    source = unquoted if options.clean_quotes else lines

    # (cut, body_start, metadata): the previous message ends at ``cut``, this
    # one's text starts at ``body_start``.
    boundaries: list[tuple[int, int, dict[str, Any]]] = []
    index = 0
    while index < len(unquoted):
        found = _match_header_block(unquoted, index)
        if found is None and options.detect_reply_separators:
            found = _match_attribution(unquoted, index)
        if found is None:
            index += 1
            continue
        end, metadata = found
        cut = index
        floor = boundaries[-1][1] if boundaries else 0
        while cut > floor and (not unquoted[cut - 1].strip() or _SEPARATOR_LINE_RE.match(unquoted[cut - 1])):
            cut -= 1
        boundaries.append((cut, end, metadata))
        index = end

    # A line repeating the text that follows it is a Gmail preview; it sits
    # first in a message's text.
    starts = [0] + [body_start for _, body_start, _ in boundaries]
    dropped: set[int] = set()
    for start in starts:
        first = next((i for i in range(start, len(unquoted)) if unquoted[i].strip()), None)
        if first is None:
            continue
        snippet = _squash(unquoted[first])
        if len(snippet) >= _PREVIEW_MIN_CHARS and _squash("\n".join(unquoted[first + 1 :])).startswith(snippet):
            dropped.add(first)

    def segment(start: int, stop: int) -> str:
        return "\n".join(source[i] for i in range(start, stop) if i not in dropped).strip("\n")

    cuts = [cut for cut, _, _ in boundaries] + [len(lines)]
    messages: list[dict[str, Any]] = [{"content": segment(0, cuts[0])}]
    for position, (_, body_start, metadata) in enumerate(boundaries):
        messages.append({**metadata, "content": segment(body_start, cuts[position + 1])})
    return messages


_QUOTE_MARKERS_RE = re.compile(r"^(?:[ \t]*>)+[ \t]?")

_HEADER_FIELD_RE = re.compile(
    r"^\s*\*{0,2}(?P<name>From|Sent|Date|To|Cc|Bcc|Subject|Reply-To|Importance)\*{0,2}\s*:\*{0,2}[ \t]*(?P<value>.*)$",
    re.IGNORECASE,
)

_SEPARATOR_LINE_RE = re.compile(
    r"^\s*(?:_{10,}|-{2,}\s*(?:Original|Forwarded)\s+Message\s*-{2,}|Begin forwarded message:)\s*$",
    re.IGNORECASE,
)

_ATTRIBUTION_RE = re.compile(r"^On\s+(?P<rest>.*\d.*?)\s+wrote\s*:\s*$", re.DOTALL)
_WROTE_ON_RE = re.compile(r"^(?P<who>\S.*?)\s+wrote\s+on\s+(?P<date>.*\d.*?)\s*:\s*$", re.DOTALL)

# Characters a preview line and the text it repeats may differ in.
_SQUASH_RE = re.compile(r"[\s\u200b\u200c\u200d\u2060\ufeff>]+")
_PREVIEW_MIN_CHARS = 30


def _squash(text: str) -> str:
    return _SQUASH_RE.sub("", text)


def _match_header_block(lines: list[str], index: int) -> tuple[int, dict[str, Any]] | None:
    """Match a quoted header block (``From:`` then ``Sent:``/``To:``/...) at ``index``."""
    first = _HEADER_FIELD_RE.match(lines[index])
    if not first or first.group("name").lower() != "from":
        return None
    fields: dict[str, str] = {"from": first.group("value").strip()}
    last = "from"
    end = index + 1
    while end < len(lines):
        line = lines[end]
        field = _HEADER_FIELD_RE.match(line)
        if field and field.group("name").lower() != "from":
            last = field.group("name").lower()
            fields[last] = field.group("value").strip()
        elif line.strip() and line[:1] in " \t" and last in fields:
            fields[last] = f"{fields[last]} {line.strip()}"  # folded continuation
        else:
            break
        end += 1
    if len(fields) < 2 or not ({"sent", "date", "subject"} & fields.keys()):
        return None
    metadata: dict[str, Any] = {"from": _clean_sender(fields["from"])}
    for key in ("to", "cc", "subject"):
        if fields.get(key):
            metadata[key] = fields[key]
    date_text = fields.get("sent") or fields.get("date")
    if date_text:
        metadata["date_text"] = re.sub(r"\s+", " ", re.sub(r"<[^<>\s]+>", "", date_text)).strip()
        metadata["date"] = parse_loose_date(date_text) or _parse_date_safely(date_text)
    return end, metadata


def _match_attribution(lines: list[str], index: int) -> tuple[int, dict[str, Any]] | None:
    """Match ``On <date>, <name> wrote:`` (or ``<name> wrote on <date>:``), wrapped over up to three lines."""
    head = lines[index].strip()
    if not head.startswith("On "):
        # "<name> wrote on <date>:" is read from one line only, so the end of
        # an ordinary paragraph is never taken for a sender.
        on_match = _WROTE_ON_RE.match(head)
        if not on_match:
            return None
        metadata: dict[str, Any] = {"from": _clean_sender(on_match.group("who"))}
        metadata["date_text"] = on_match.group("date").strip()
        metadata["date"] = parse_loose_date(on_match.group("date"))
        return index + 1, metadata
    joined = ""
    for offset in range(3):
        if index + offset >= len(lines) or not lines[index + offset].strip():
            return None
        joined = f"{joined} {lines[index + offset].strip()}".strip()
        on_match = _ATTRIBUTION_RE.match(joined)
        if on_match:
            return index + offset + 1, _parse_attribution(on_match.group("rest"))
        if len(joined) > 300:
            return None
    return None


def _parse_attribution(rest: str) -> dict[str, Any]:
    """Split ``<date>, <name>`` from an attribution line into sender and date."""
    rest = re.sub(r"\s+", " ", rest).strip()
    matched = _match_loose_date(rest)
    if matched is None:
        # No date we can read: a trailing "Name <address>" is still the sender.
        sender = re.search(r"(?:^|,\s*)([^,]*<[^<>\s]+@[^<>\s]+>)\s*$", rest)
        if sender:
            return {"from": _clean_sender(sender.group(1)), "date_text": rest[: sender.start()].strip(" ,")}
        return {"date_text": rest}
    date, end = matched
    return {
        "from": _clean_sender(rest[end:].lstrip(" ,;")),
        "date": date,
        "date_text": rest[:end].strip(" ,"),
    }


def _clean_sender(sender: str) -> str:
    """Normalize a quoted sender: ``Name [mailto:a@b]`` becomes ``Name <a@b>``; quotes go."""
    sender = re.sub(r"\[mailto:([^\]]+)\]", r"<\1>", sender)
    sender = re.sub(r"\s+", " ", sender).strip()
    return re.sub(r'^"([^"]*)"\s*(?=<)', r"\1 ", sender)


def sender_display_name(sender: str) -> str:
    """Return the display name of ``Name <address>``, or the address when there is none."""
    match = re.match(r'^\s*"?(?P<name>[^"<]*?)"?\s*<(?P<address>[^<>]+)>\s*$', sender or "")
    if match:
        return match.group("name").strip() or match.group("address").strip()
    return (sender or "").strip()


_REPLY_PREFIX_RE = re.compile(r"^\s*(?:(?:re|fw|fwd|aw|wg|sv|vs|tr)\s*(?:\[\d+\])?\s*:\s*)+", re.IGNORECASE)


_REPLY_ONLY_PREFIX_RE = re.compile(r"^\s*(?:(?:re|aw|sv|vs)\s*(?:\[\d+\])?\s*:\s*)+", re.IGNORECASE)


def thread_subject(subject: str, *, keep_forward: bool = False) -> str:
    """Strip reply and forward prefixes (``RE: FW: Re:``) from a subject.

    With ``keep_forward``, only the leading reply prefixes go, so a forwarded
    thread still reads ``Fwd: ...``.
    """
    pattern = _REPLY_ONLY_PREFIX_RE if keep_forward else _REPLY_PREFIX_RE
    return pattern.sub("", subject or "").strip()


# Links a mail client added when it wrote a plain-text body: Outlook prints a
# link as ``text<url>``, so an address reads ``a@b<mailto:a@b>``; Gmail links
# street addresses and dates to Maps and routes links through google.com/url.
_GMAIL_MAPS_LINK_RE = re.compile(r"<https?://(?:www\.)?google\.[a-z.]+/maps/[^<>\s]*>")
_GOOGLE_REDIRECT_RE = re.compile(r"<https?://(?:www\.)?google\.[a-z.]+/url\?(?:[^<>\s]*?&)?q=([^&<>\s]+)[^<>\s]*>")
_TEL_LINK_RE = re.compile(r"<tel:[^<>\s]*>")
_TEXT_THEN_LINK_RE = re.compile(r"(?P<text>[^\s<>;,(\[]+)<(?P<url>(?:mailto:|https?://)[^<>\s]+)>")


def _link_key(text: str) -> str:
    text = re.sub(r"^(?:mailto:|https?://)", "", text.strip().lower())
    text = text.removeprefix("www.")
    return text.rstrip("/")


def _drop_self_link(match: re.Match[str]) -> str:
    text = match.group("text")
    return text if _link_key(text) == _link_key(match.group("url")) else match.group(0)


def clean_plain_text_links(content: str) -> str:
    """Remove the links a mail client added to a plain-text body.

    Drops Gmail's Maps links on street addresses and dates, ``<tel:...>``
    after phone numbers, and a link whose target only repeats its text
    (``a@b<mailto:a@b>``, ``example.com<http://example.com>``). Gmail's
    ``google.com/url?q=`` redirects are unwrapped first. A link with other
    text (``click here<https://...>``) is kept.

    Parameters
    ----------
    content : str
        Plain-text body.

    Returns
    -------
    str
        The body without those links.

    """
    content = _GMAIL_MAPS_LINK_RE.sub("", content)
    content = _GOOGLE_REDIRECT_RE.sub(lambda m: f"<{unquote(m.group(1))}>", content)
    content = _TEL_LINK_RE.sub("", content)
    return _TEXT_THEN_LINK_RE.sub(_drop_self_link, content)


def _attachment_result_to_node(result: dict[str, Any], filename: str, is_image: bool) -> Node | None:
    r"""Turn a ``process_attachment`` result into an inline AST node.

    Images become :class:`Image` nodes; other attachments become :class:`Link`
    nodes, except under ``alt_text_mode="plain_filename"`` where the result is a
    bare filename with no link syntax and so becomes :class:`Text`. Returning
    real nodes -- rather than the result's Markdown string -- keeps the email
    parsers from splicing Markdown into a plain-text body, where the renderer
    would escape it into ``!\[pic.png\]``.

    Parameters
    ----------
    result : dict[str, Any]
        Result dictionary from :func:`process_attachment`.
    filename : str
        Attachment filename, used as fallback link/alt text.
    is_image : bool
        Whether the attachment is an image.

    Returns
    -------
    Node or None
        Inline node for the attachment, or ``None`` if the result is empty.

    """
    markdown = result.get("markdown") or ""
    if not markdown:
        return None

    if is_image:
        return attachment_result_to_image_node(result, fallback_alt_text=filename)

    # ``plain_filename`` mode emits the bare name with no link syntax; every
    # other mode emits ``[text](...)``, so keep the link shape there.
    if not markdown.startswith("["):
        return Text(content=filename)

    match = re.match(r"^\[([^]]*)]", markdown)
    text = (match.group(1) if match else "") or filename
    return Link(url=result.get("url") or "", content=[Text(content=text)], title=None)


def build_attachment_nodes(msg: Message, options: EmlOptions) -> tuple[list[Node], dict[str, str]]:
    r"""Process email attachments and return block-level AST nodes.

    Extracts attachments from an email message and processes them according to
    the configured attachment mode, emitting an optional section heading
    followed by a paragraph of :class:`Image`/:class:`Link` nodes.

    This replaces the older string-returning helper. The Markdown it produced
    was concatenated onto the message body, which for a plain-text body (the
    common case) was then emitted as :class:`Text` and escaped by the Markdown
    renderer -- turning the attachment section into ``\## Attachments`` and
    ``!\[pic.png\]``.

    Parameters
    ----------
    msg : Message
        Email message object containing attachments
    options : EmlOptions
        Configuration options for attachment processing

    Returns
    -------
    tuple[list[Node], dict[str, str]]
        Tuple of (block-level AST nodes for the attachment section, footnotes dict)

    """
    if options.attachment_mode == "skip":
        return [], {}

    attachments: list[Node] = []
    collected_footnotes: dict[str, str] = {}
    attachment_count = 0

    for part in msg.walk():
        # Skip the main message parts
        if part.get_content_maintype() == "multipart":
            continue

        # Check if this is an attachment
        content_disposition = part.get("Content-Disposition")
        if content_disposition and "attachment" in content_disposition:
            attachment_count += 1
            filename = part.get_filename()
            if not filename:
                filename = f"attachment_{attachment_count}"

            # Get attachment data
            attachment_data = part.get_payload(decode=True)
            if not isinstance(attachment_data, (bytes, type(None))):
                attachment_data = None

            # Check attachment size limits for security
            if attachment_data and isinstance(attachment_data, bytes):
                if len(attachment_data) > options.max_asset_size_bytes:
                    # Skip attachment that exceeds size limit
                    continue

            # Determine if it's an image
            content_type = part.get_content_type()
            is_image = content_type.startswith("image/") if content_type else False

            # Process using unified attachment handling
            result = process_attachment(
                attachment_data=attachment_data,
                attachment_name=filename,
                alt_text=filename,
                attachment_mode=options.attachment_mode,
                attachment_output_dir=options.attachment_output_dir,
                attachment_base_url=options.attachment_base_url,
                is_image=is_image,
                alt_text_mode=options.alt_text_mode,
            )

            # Collect footnote info if present
            if result.get("footnote_label") and result.get("footnote_content"):
                collected_footnotes[result["footnote_label"]] = result["footnote_content"]

            node = _attachment_result_to_node(result, filename, is_image)
            if node is not None:
                attachments.append(node)

    if not attachments:
        return [], collected_footnotes

    nodes: list[Node] = []
    if options.include_attach_section_heading:
        nodes.append(Heading(level=2, content=[Text(content=options.attach_section_title)]))

    # One paragraph holding every attachment, separated by soft breaks, which
    # matches the single-newline join the string version used.
    inline: list[Node] = []
    for index, node in enumerate(attachments):
        if index:
            inline.append(LineBreak(soft=True))
        inline.append(node)
    nodes.append(Paragraph(content=inline))

    return nodes, collected_footnotes


def parse_markdown_body(content: str) -> list[Node]:
    """Parse already-Markdown body content into rich AST nodes.

    Used for email bodies that were converted from HTML or RTF, so their
    formatting (headings, emphasis, lists, links) survives into the rendered
    output instead of being flattened to escaped plain text.

    Returns an empty list on any failure so the caller can fall back to the
    plain-text path. Raw HTML in the Markdown is not passed through here; the
    downstream Markdown renderer escapes HTMLInline/HTMLBlock by default.

    Parameters
    ----------
    content : str
        Markdown body content to parse.

    Returns
    -------
    list[Node]
        Parsed AST nodes, or an empty list if parsing failed.

    """
    try:
        from all2md.api import to_ast

        doc = to_ast(BytesIO(content.encode("utf-8")), source_format="markdown")
        return list(doc.children)
    except Exception:
        # Malformed/unsupported markdown -- let the caller flatten to text.
        return []


def parse_email_body(content: str, *, is_markdown: bool = False) -> list[Node]:
    r"""Parse an email body into AST nodes safely.

    For bodies converted from HTML or RTF (``is_markdown=True``) the content is
    already Markdown, so it is parsed back into rich AST nodes (headings,
    emphasis, lists, links). For genuine plain-text bodies the content is
    treated as plain text and split into paragraphs, which keeps incidental
    Markdown characters from being interpreted.

    Shared by the EML, MBOX and Outlook parsers so all three honour the
    ``content_is_markdown`` flag that :func:`parse_single_message` sets. RTF
    bodies are always converted to Markdown, so an Outlook-originated message
    reaching the mbox or PST path would otherwise render as ``\## Heading``.

    Either way no raw HTML is passed through: :func:`parse_markdown_body` relies
    on the Markdown renderer's ``html_passthrough_mode`` (``"escape"`` by
    default) to neutralize any HTMLInline/HTMLBlock nodes, and never uses
    HTMLInline directly.

    Parameters
    ----------
    content : str
        Email body content (plain text, or Markdown when ``is_markdown``).
    is_markdown : bool, default False
        Whether ``content`` is Markdown that should be parsed for structure.

    Returns
    -------
    list[Node]
        List of AST nodes.

    """
    if is_markdown:
        rich_nodes = parse_markdown_body(content)
        if rich_nodes:
            return rich_nodes
        # Fall through to plain-text handling if parsing yielded nothing.

    nodes: list[Node] = []

    # Split content into paragraphs (by double newlines)
    paragraphs = re.split(r"\n\n+", content.strip())

    for para_text in paragraphs:
        para_text = para_text.strip()
        if not para_text:
            continue

        # Create paragraph with Text nodes
        # This is safe and doesn't bypass sanitization like HTMLInline would
        nodes.append(Paragraph(content=[Text(content=para_text)]))

    return nodes if nodes else [Paragraph(content=[Text(content=content)])]


def clean_message(raw: str, options: EmlOptions) -> str:
    """Clean and normalize email message content with enhanced processing.

    Processes raw email content to remove security-related URL redirects,
    clean up quoted message formatting, and normalize line structures.
    Uses configurable patterns for comprehensive cleaning.

    Parameters
    ----------
    raw : str
        Raw email message content that may contain URL redirects, quoted
        text markers, and other email client formatting artifacts.
    options : EmlOptions
        Configuration options for content cleaning and processing.

    Returns
    -------
    str
        Cleaned message content with unwanted elements removed and
        quote formatting normalized according to configuration.

    Notes
    -----
    - Removes lines containing configured URL wrapper domains
    - Handles various quote prefixes (>, >>, etc.) if quote cleaning enabled
    - Converts standalone quote markers to empty lines
    - Preserves overall message structure and readability
    - Configurable URL cleaning patterns for different security services

    """
    if not raw:
        return ""

    # Get URL wrappers to clean
    url_wrappers = options.url_wrappers or DEFAULT_URL_WRAPPERS

    # Clean URL wrappers first if enabled
    if options.clean_wrapped_urls:
        raw = _clean_wrapped_urls(raw, url_wrappers)

    # Clean quotes if enabled
    if options.clean_quotes:
        raw = _clean_quoted_content(raw)

    return raw.strip()


def _clean_wrapped_urls(content: str, url_wrappers: list[str]) -> str:
    """Remove wrapped URLs from various security services.

    Parameters
    ----------
    content : str
        Content containing potentially wrapped URLs.
    url_wrappers : list[str]
        List of URL wrapper domains to clean.

    Returns
    -------
    str
        Content with wrapped URLs cleaned.

    """
    lines = content.split("\n")
    cleaned_lines = []

    for line in lines:
        # Skip lines that contain wrapped URLs
        if any(f"<https://{wrapper}/" in line or f"https://{wrapper}/" in line for wrapper in url_wrappers):
            continue

        # Also clean inline wrapped URLs by extracting the original URL
        for wrapper in url_wrappers:
            # Pattern to match wrapped URLs and extract original
            pattern = rf"https://{re.escape(wrapper)}/[^?\s]*\?[^=]*=([^&\s]+)"
            line = re.sub(pattern, _unwrap_url, line)

        cleaned_lines.append(line)

    return "\n".join(cleaned_lines)


def _unwrap_url(match: re.Match[str]) -> str:
    """Extract original URL from wrapped URL match.

    Parameters
    ----------
    match : re.Match
        Regex match object containing wrapped URL.

    Returns
    -------
    str
        Unwrapped URL or original wrapped URL if unwrapping fails.

    """
    try:
        wrapped_url = match.group(1)
        return unquote(wrapped_url)
    except Exception:
        return match.group(0)  # Return original if unwrapping fails


def _clean_quoted_content(content: str) -> str:
    """Clean quoted email content with enhanced quote detection.

    Parameters
    ----------
    content : str
        Content containing quoted email text.

    Returns
    -------
    str
        Content with quotes cleaned and normalized.

    """
    lines = content.split("\n")
    cleaned_lines = []

    for line in lines:
        # Handle various quote patterns
        if line == ">":
            # Standalone quote marker becomes empty line
            cleaned_lines.append("")
        elif line.startswith("> "):
            # Standard quote prefix - remove it
            cleaned_lines.append(line[2:])
        elif re.match(r"^>{2,}\s*", line):
            # Multiple quote levels (>>, >>>, etc.)
            # Count quote levels and remove them
            quote_match = re.match(r"^(>{2,})\s*", line)
            if quote_match:
                quote_prefix = quote_match.group(1)
                cleaned_lines.append(line[len(quote_prefix) :].lstrip())
        elif line.strip().startswith("|"):
            # Some email clients use | for quoting
            cleaned_lines.append(line.lstrip("| "))
        else:
            # Regular line - keep as is
            cleaned_lines.append(line)

    return "\n".join(cleaned_lines)


_BOILERPLATE_MIN_CHARS = 120


def collapse_boilerplate(nodes: list[Node], seen: set[str], options: EmlOptions) -> list[Node]:
    """Drop long paragraphs that were already shown (``collapse_boilerplate``).

    Parameters
    ----------
    nodes : list[Node]
        One message's body nodes.
    seen : set[str]
        Paragraph texts shown so far, updated in place. Use one set for a
        whole document.
    options : EmlOptions
        Nothing is dropped unless ``collapse_boilerplate`` is set.

    Returns
    -------
    list[Node]
        The nodes to show. Only top-level paragraphs of at least 120
        characters, ignoring whitespace, are ever dropped.

    """
    if not options.collapse_boilerplate:
        return nodes
    kept: list[Node] = []
    for node in nodes:
        if isinstance(node, Paragraph):
            key = _squash(extract_text(node)).casefold()
            if len(key) >= _BOILERPLATE_MIN_CHARS:
                if key in seen:
                    continue
                seen.add(key)
        kept.append(node)
    return kept


def format_email_thread(
    messages: list[dict[str, Any]], options: EmlOptions, *, subject: str | None = None
) -> list[Node]:
    """Lay out an email thread as AST nodes: the subject once, then each message.

    The subject is an H1 (``subject_as_h1``), with reply prefixes (``RE:``)
    removed when there is more than one message; ``Fwd:`` stays. Each message gets an H2
    naming its sender and date, a paragraph of ``From:``/``To:``/``Cc:``
    lines (with ``Subject:`` when it differs from the thread's), its body and
    a thematic break.

    Parameters
    ----------
    messages : list[dict[str, Any]]
        Messages in display order, as dictionaries with ``from``, ``to``,
        ``cc``, ``subject``, ``date`` (a datetime) or ``date_text`` (a date
        that could not be read), ``content`` with ``content_is_markdown``, or
        ``content_nodes``, and ``attachment_nodes``.
    options : EmlOptions
        Formatting options (``subject_as_h1``, ``include_headers``, date
        format).
    subject : str | None, optional
        The thread's subject. Defaults to the first message that has one.

    Returns
    -------
    list[Node]
        The document's children.

    """
    children: list[Node] = []
    if subject is None:
        subject = next((m["subject"] for m in messages if m.get("subject")), "")
    shown_subject = thread_subject(subject, keep_forward=True) if len(messages) > 1 else (subject or "").strip()
    if options.subject_as_h1 and shown_subject:
        children.append(Heading(level=1, content=[Text(content=shown_subject)]))

    seen: set[str] = set()
    for item in messages:
        if options.include_headers:
            sender = sender_display_name(item.get("from", ""))
            date = item.get("date")
            date_text = format_eml_date(date, options) if date is not None else item.get("date_text", "")
            heading = " \u2014 ".join(part for part in (sender, date_text) if part)
            if heading:
                children.append(Heading(level=2, content=[Text(content=heading)]))

            header_lines = []
            if item.get("from"):
                header_lines.append(f"From: {item['from']}")
            if item.get("to"):
                header_lines.append(f"To: {item['to']}")
            if item.get("cc"):
                header_lines.append(f"cc: {item['cc']}")
            message_subject = item.get("subject")
            if message_subject and (
                not options.subject_as_h1 or thread_subject(message_subject) != thread_subject(shown_subject)
            ):
                header_lines.append(f"Subject: {message_subject}")
            if header_lines:
                children.append(Paragraph(content=[Text(content="\n".join(header_lines))]))

        # Bodies converted from HTML/RTF are already Markdown and get re-parsed
        # into rich nodes; plain text stays plain (and escaped).
        content = item.get("content", "")
        body: list[Node] = item.get("content_nodes") or []
        if content.strip():
            body = parse_email_body(content, is_markdown=item.get("content_is_markdown", False))
        children.extend(collapse_boilerplate(body, seen, options))

        # Attachments are real AST nodes, not Markdown spliced into the body.
        children.extend(item.get("attachment_nodes") or [])
        children.append(ThematicBreak())

    return children


class EmlToAstConverter(BaseParser):
    """Convert email messages to AST representation.

    This converter processes parsed email data and builds an AST
    that can be rendered to various markdown flavors.

    Parameters
    ----------
    options : EmlOptions or None
        Conversion options

    """

    def __init__(self, options: EmlOptions | None = None, progress_callback: ProgressCallback | None = None):
        """Initialize the EML parser with options and progress callback."""
        BaseParser._validate_options_type(options, EmlOptions, "eml")
        options = options or EmlOptions()
        super().__init__(options, progress_callback)
        self.options: EmlOptions = options
        self._attachment_footnotes: dict[str, str] = {}  # label -> content for footnote definitions

    def parse(self, input_data: str | Path | IO[bytes] | bytes) -> Document:
        """Parse EML file into an AST Document.

        Parameters
        ----------
        input_data : str, Path, IO[bytes], or bytes
            The input email document to parse. Can be:
            - File path (str or Path)
            - File-like object in binary mode
            - Raw email bytes

        Returns
        -------
        Document
            AST Document node representing the parsed email structure

        Raises
        ------
        MalformedFileError
            If parsing fails due to invalid email format
        ParsingError
            If content processing fails
        ValidationError
            If input type is not supported

        """
        # Reset parser state to prevent leakage across parse calls
        self._attachment_footnotes = {}

        # Parse the email message
        try:
            if isinstance(input_data, (str, Path)):
                # Use binary file reading to avoid encoding assumptions
                with open(input_data, "rb") as f:
                    eml_msg = message_from_binary_file(f, policy=policy.default)
            elif isinstance(input_data, bytes):
                eml_msg = message_from_bytes(input_data, policy=policy.default)
            elif hasattr(input_data, "read"):
                # Handle IO[bytes] - read binary data and parse directly
                if hasattr(input_data, "seek"):
                    input_data.seek(0)  # Ensure we're at the beginning
                content = input_data.read()
                eml_msg = message_from_bytes(content, policy=policy.default)
            else:
                raise ValidationError(
                    f"Unsupported input type: {type(input_data).__name__}. Expected str, Path, or binary file object",
                    parameter_name="input_data",
                    parameter_value=input_data,
                )
        except Exception as e:
            if isinstance(e, ValidationError):
                raise
            else:
                raise MalformedFileError(
                    f"Failed to parse email data: {e!r}",
                    file_path=str(input_data) if isinstance(input_data, (str, Path)) else None,
                    original_error=e,
                ) from e

        # Parse the message content
        try:
            # Parse the primary message
            message = parse_single_message(eml_msg, self.options)

            # Process attachments if needed. These become AST nodes carried
            # alongside the body rather than Markdown appended to it -- appending
            # left the section to be escaped as plain text on text/plain bodies.
            if self.options.attachment_mode != "skip":
                attachment_nodes, attachment_footnotes = build_attachment_nodes(eml_msg, self.options)
                # Merge footnotes from attachments
                self._attachment_footnotes.update(attachment_footnotes)
                if attachment_nodes:
                    message["attachment_nodes"] = attachment_nodes

            # Plain-text bodies carry the links the sending client wrote out
            # (``a@b<mailto:a@b>``, Gmail's Maps links); they go before the
            # split so quoted headers read cleanly.
            if message["content"] and not message.get("content_is_markdown"):
                message["content"] = clean_plain_text_links(message["content"])

            messages: list[dict[str, Any]] = [message]
            from_html = False
            if self.options.preserve_thread_structure and message["content"]:
                cleaned_content = message["content"].replace("\u200b", "").replace("\ufeff", "").replace("\u202f", " ")
                parts = split_chain(cleaned_content, self.options)
                # The first part is this email's own text; the rest are the
                # messages it quotes, newest first.
                # The HTML body keeps the quote nesting the plain text lost, so
                # it is used when it accounts for every message found there.
                html_parts = self._split_html_body(eml_msg, message)
                if html_parts and len(html_parts) >= len(parts):
                    parts, from_html = html_parts, True
                    message["content_nodes"] = parts[0]["content_nodes"]
                else:
                    for part in parts[1:]:
                        part["content_is_markdown"] = message.get("content_is_markdown", False)
                message["content"] = parts[0]["content"]
                messages.extend(parts[1:])

            for msg in messages:
                if "content" in msg and not from_html:
                    msg["content"] = clean_message(msg["content"], self.options)

            # Order by place in the chain, not by date: a quoted message's
            # date may be missing, unreadable or in its sender's local time,
            # while a reply always sits above the message it quotes.
            if self.options.sort_order != "desc":
                messages.reverse()

            # Extract metadata from original message
            metadata = self.extract_metadata(eml_msg)

            # Convert to AST
            doc = self.format_email_chain_as_ast(messages, subject=message.get("subject") or None)
            doc.metadata = metadata.to_dict()
            return doc

        except Exception as e:
            if isinstance(e, ParsingError):
                raise
            raise ParsingError(
                f"Failed to process email content: {str(e)}", parsing_stage="content_processing", original_error=e
            ) from e

    def _split_html_body(self, eml_msg: Any, message: dict[str, Any]) -> list[dict[str, Any]] | None:
        """Split the HTML body into its messages, or None when it must not be used.

        An HTML-only body the options leave unconverted, and a body in several
        text parts (a mailing list's footer), keep the existing path.
        """
        if not self.options.include_html_parts or not isinstance(eml_msg, EmailMessage):
            return None
        types = [part.get_content_type() for part in eml_msg.walk() if not part.is_multipart()]
        if types.count("text/html") != 1 or types.count("text/plain") > 1:
            return None
        has_plain = self.options.include_plain_parts and "text/plain" in types
        if not has_plain and not message.get("content_is_markdown"):
            return None
        body = eml_msg.get_body(preferencelist=("html",))
        if body is None:
            return None

        from all2md.parsers._eml_html_thread import split_html_thread

        return split_html_thread(_extract_part_content(body, self.options), self.options)

    def format_email_chain_as_ast(self, eml_chain: list[dict[str, Any]], subject: str | None = None) -> Document:
        """Convert email chain to AST Document.

        Parameters
        ----------
        eml_chain : list[dict[str, Any]]
            Messages in display order, as dictionaries with 'from', 'to',
            'cc', 'subject', 'date' (or 'date_text') and 'content'.
        subject : str | None, optional
            The email's subject, shown once as the H1. Defaults to the first
            message's.

        Returns
        -------
        Document
            AST document node

        """
        children = format_email_thread(eml_chain, self.options, subject=subject)

        # Append attachment footnote definitions if any were collected
        if self.options.attachments_footnotes_section:
            self._append_attachment_footnotes(
                children, self._attachment_footnotes, self.options.attachments_footnotes_section
            )

        return Document(children=children)

    def _parse_email_content(self, content: str, *, is_markdown: bool = False) -> list[Node]:
        """Parse email body content into AST nodes safely.

        Thin wrapper over the module-level :func:`parse_email_body`, which the
        MBOX and Outlook parsers share so the three email paths agree.

        Parameters
        ----------
        content : str
            Email body content (plain text, or Markdown when ``is_markdown``).
        is_markdown : bool, default False
            Whether ``content`` is Markdown that should be parsed for structure.

        Returns
        -------
        list[Node]
            List of AST nodes.

        """
        return parse_email_body(content, is_markdown=is_markdown)

    def _format_date(self, dt: datetime.datetime | None) -> str:
        """Format datetime according to EmlOptions configuration.

        Parameters
        ----------
        dt : datetime.datetime | None
            Datetime to format

        Returns
        -------
        str
            Formatted date string

        """
        if dt is None:
            return ""

        if self.options.date_format_mode == "iso8601":
            return dt.isoformat()
        elif self.options.date_format_mode == "locale":
            return dt.strftime("%c")
        else:  # strftime mode
            return dt.strftime(self.options.date_strftime_pattern)

    def extract_metadata(self, document: Any) -> DocumentMetadata:
        """Extract metadata from email message.

        Parameters
        ----------
        document : EmailMessage | Message
            Email message object

        Returns
        -------
        DocumentMetadata
            Extracted metadata

        """
        metadata = DocumentMetadata()

        # Extract subject as title
        subject = document.get("Subject", "")
        if subject:
            metadata.title = subject.strip()

        # Extract from address as author
        from_header = document.get("From", "")
        if from_header:
            # Parse email addresses
            from_list = getaddresses([from_header])
            if from_list:
                name, email = from_list[0]
                metadata.author = name if name else email

        # Extract date
        date_obj = _parse_date_with_fallback(document)
        if date_obj:
            metadata.creation_date = date_obj

        # Extract additional email-specific metadata
        to_header = document.get("To", "")
        if to_header:
            to_list = getaddresses([to_header])
            metadata.custom["to"] = [f"{name} <{email}>" if name else email for name, email in to_list]

        cc_header = document.get("Cc", "")
        if cc_header:
            cc_list = getaddresses([cc_header])
            metadata.custom["cc"] = [f"{name} <{email}>" if name else email for name, email in cc_list]

        # Message ID
        message_id = document.get("Message-ID", "")
        if message_id:
            metadata.custom["message_id"] = message_id.strip()

        # Reply-To
        reply_to = document.get("Reply-To", "")
        if reply_to:
            metadata.custom["reply_to"] = reply_to.strip()

        # In-Reply-To (for threading)
        in_reply_to = document.get("In-Reply-To", "")
        if in_reply_to:
            metadata.custom["in_reply_to"] = in_reply_to.strip()

        # References (for threading)
        references = document.get("References", "")
        if references:
            metadata.custom["references"] = references.strip()

        # X-Mailer or User-Agent
        mailer = document.get("X-Mailer", "") or document.get("User-Agent", "")
        if mailer:
            metadata.creator = mailer.strip()

        # Priority/Importance
        priority = document.get("X-Priority", "") or document.get("Importance", "")
        if priority:
            metadata.custom["priority"] = priority.strip()

        # Content type
        content_type = document.get_content_type()
        if content_type:
            metadata.custom["content_type"] = content_type

        # Organization
        org = document.get("Organization", "")
        if org:
            metadata.custom["organization"] = org.strip()

        return metadata


# Converter metadata for registration
CONVERTER_METADATA = ConverterMetadata(
    format_name="eml",
    extensions=[".eml"],
    mime_types=["message/rfc822"],
    magic_bytes=[
        (b"Return-Path:", 0),
        (b"Received:", 0),
        (b"From:", 0),
        (b"To:", 0),
        (b"Subject:", 0),
        (b"Content-Type:", 0),
        (b"MIME-Version:", 0),
    ],
    parser_class=EmlToAstConverter,
    renderer_class=None,
    parser_required_packages=[],
    renderer_required_packages=[],
    parser_options_class=EmlOptions,
    renderer_options_class=None,
    description="Convert email messages to Markdown",
    priority=6,
)
