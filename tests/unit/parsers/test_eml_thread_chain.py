"""Reply chains in a plain-text .eml body: splitting, sender and date, order, link noise.

The fixture is a synthetic look-alike of an Outlook reply to a Gmail thread:
Outlook header blocks (one with a Gmail Maps link inside its ``Sent:`` date),
Gmail's hidden preview line, an ``On <date>, <name> wrote:`` line wrapped over
two lines, ``>`` quoting, an ``-----Original Message-----`` separator, and
Outlook's ``text<url>`` links.
"""

from __future__ import annotations

import datetime
from email.message import EmailMessage

import pytest

from all2md import to_markdown
from all2md.options import EmlOptions
from all2md.parsers.eml import (
    _parse_date_safely,
    clean_plain_text_links,
    parse_loose_date,
    split_chain,
    thread_subject,
)

DASH = chr(0x2014)

MAPS = "<https://www.google.com/maps/search/100+Main+Street?entry=gmail&source=g>"

BODY = f"""Hi all,

Updated checklist attached.

Thanks,
Dana
Dana Reyes | 100 Main Street{MAPS} Springfield
dana@example.com<mailto:dana@example.com>
P: (555) 010-0000<tel:(555)%20010-0000>

________________________________
From: Bob Lee <bob@example.org<mailto:bob@example.org>>
Sent: Monday, November 30,{MAPS} 2026 4:52 PM
To: Dana Reyes <dana@example.com<mailto:dana@example.com>>
Cc: Carol Diaz <carol@example.com<mailto:carol@example.com>>
Subject: Re: Project Alpha - Plan

Got it, thanks. See the notes here<https://example.com/notes>. On Mon, Nov 30, 2026 at 4:50PM Dana Reyes <dana@example.com> wrote: Bob, The tracker is att
Got it, thanks. See the notes here<https://example.com/notes>.

On Mon, Nov 30, 2026 at 4:50 PM Dana Reyes <dana@example.com<mailto:dana@example.com>>
wrote:

> Bob,
>
> The tracker is attached.
>
> -----Original Message-----
> From: Bob Lee [mailto:bob@example.org]
> Sent: Saturday, November 28, 2026 9:05 AM
> To: Dana Reyes
> Subject: Project Alpha - Plan
>
> Can you send the tracker?
> On second thought I wrote:
> nothing yet, so no rush.
"""


def _thread_email() -> bytes:
    msg = EmailMessage()
    msg["From"] = "Dana Reyes <dana@example.com>"
    msg["To"] = "Bob Lee <bob@example.org>"
    msg["Subject"] = "RE: Project Alpha - Plan"
    msg["Date"] = "Tue, 01 Dec 2026 15:00:00 +0000"
    msg.set_content(BODY)
    return msg.as_bytes()


def _headings(markdown: str, level: int) -> list[str]:
    prefix = "#" * level + " "
    return [line[len(prefix) :] for line in markdown.splitlines() if line.startswith(prefix)]


@pytest.mark.unit
class TestReplyChainOutput:
    def test_messages_oldest_first_with_sender_and_date(self) -> None:
        markdown = to_markdown(_thread_email(), source_format="eml")

        assert _headings(markdown, 2) == [
            f"Bob Lee {DASH} 11/28/26 09:05",
            f"Dana Reyes {DASH} 11/30/26 16:50",
            f"Bob Lee {DASH} 11/30/26 16:52",
            f"Dana Reyes {DASH} 12/01/26 15:00",
        ]

    def test_desc_order_is_newest_first(self) -> None:
        markdown = to_markdown(_thread_email(), source_format="eml", parser_options=EmlOptions(sort_order="desc"))

        assert _headings(markdown, 2) == [
            f"Dana Reyes {DASH} 12/01/26 15:00",
            f"Bob Lee {DASH} 11/30/26 16:52",
            f"Dana Reyes {DASH} 11/30/26 16:50",
            f"Bob Lee {DASH} 11/28/26 09:05",
        ]

    def test_thread_subject_once_without_reply_prefix(self) -> None:
        markdown = to_markdown(_thread_email(), source_format="eml")

        assert _headings(markdown, 1) == ["Project Alpha - Plan"]
        # Every message's subject is the thread's, so none repeats it.
        assert "Subject:" not in markdown

    def test_gmail_preview_line_dropped(self) -> None:
        markdown = to_markdown(_thread_email(), source_format="eml")

        assert markdown.count("Got it, thanks.") == 1
        assert "tracker is att\n" not in markdown

    def test_client_links_removed_and_real_links_kept(self) -> None:
        markdown = to_markdown(_thread_email(), source_format="eml")

        assert "mailto:" not in markdown
        assert "google.com/maps" not in markdown
        assert "tel:" not in markdown
        assert "100 Main Street Springfield" in markdown
        assert "https://example.com/notes" in markdown

    def test_separators_and_attribution_lines_not_in_bodies(self) -> None:
        markdown = to_markdown(_thread_email(), source_format="eml")

        assert "Original Message" not in markdown
        assert "________" not in markdown
        assert "wrote:\n" not in markdown.replace("On second thought I wrote:\n", "")

    def test_attribution_without_a_date_is_body_text(self) -> None:
        markdown = to_markdown(_thread_email(), source_format="eml")

        oldest = markdown.split(f"## Bob Lee {DASH} 11/28/26 09:05", 1)[1].split("---", 1)[0]
        assert "On second thought I wrote:" in oldest
        assert "nothing yet, so no rush." in oldest
        assert not any(line.lstrip().startswith((">", "\\>")) for line in oldest.splitlines())

    def test_quoted_header_fields_kept(self) -> None:
        markdown = to_markdown(_thread_email(), source_format="eml")

        assert "cc: Carol Diaz \\<carol@example.com>" in markdown


@pytest.mark.unit
class TestSplitChain:
    def test_document_order_and_metadata(self) -> None:
        parts = split_chain(clean_plain_text_links(BODY), EmlOptions())

        assert len(parts) == 4
        assert "from" not in parts[0]
        assert [p.get("from") for p in parts[1:]] == [
            "Bob Lee <bob@example.org>",
            "Dana Reyes <dana@example.com>",
            "Bob Lee <bob@example.org>",
        ]
        assert parts[1]["date"] == datetime.datetime(2026, 11, 30, 16, 52)
        assert parts[1]["cc"] == "Carol Diaz <carol@example.com>"
        assert parts[2]["date"] == datetime.datetime(2026, 11, 30, 16, 50)
        assert parts[3]["date"] == datetime.datetime(2026, 11, 28, 9, 5)

    def test_reply_separators_off_keeps_attribution_in_body(self) -> None:
        parts = split_chain(clean_plain_text_links(BODY), EmlOptions(detect_reply_separators=False))

        # Header blocks still split; the "On ... wrote:" message stays inside Bob's.
        assert len(parts) == 3
        assert "wrote:" in parts[1]["content"]

    def test_attribution_mid_line_does_not_split(self) -> None:
        body = "See below. On Mon, Nov 30, 2026 at 4:50 PM Dana <d@example.com> wrote: hi\nmore text"
        assert len(split_chain(body, EmlOptions())) == 1

    def test_wrote_on_form(self) -> None:
        body = "Agreed.\n\nDana Reyes <d@example.com> wrote on Nov 30, 2026 4:50 PM:\n> Ship it?"
        parts = split_chain(body, EmlOptions())

        assert len(parts) == 2
        assert parts[1]["from"] == "Dana Reyes <d@example.com>"
        assert parts[1]["date"] == datetime.datetime(2026, 11, 30, 16, 50)
        assert parts[1]["content"] == "Ship it?"

    def test_wrote_on_not_read_across_lines(self) -> None:
        body = "We met on Friday.\nAlice wrote on 3/4:\nnothing"
        parts = split_chain(body, EmlOptions())

        assert len(parts) == 2
        assert parts[1]["from"] == "Alice"

    def test_forward_header_block(self) -> None:
        body = (
            "FYI.\n\n---------- Forwarded message ---------\n"
            "From: Ann <ann@example.com>\nDate: Thu, Nov 26, 2026 at 8:15 AM\n"
            "Subject: Budget\nTo: Dana <d@example.com>\n\nNumbers attached."
        )
        parts = split_chain(body, EmlOptions())

        assert parts[0]["content"] == "FYI."
        assert parts[1]["subject"] == "Budget"
        assert parts[1]["date"] == datetime.datetime(2026, 11, 26, 8, 15)
        assert parts[1]["content"] == "Numbers attached."

    def test_forwarded_subject_kept_in_heading(self) -> None:
        msg = EmailMessage()
        msg["From"] = "Dana <d@example.com>"
        msg["To"] = "Bob <b@example.org>"
        msg["Subject"] = "Fwd: Budget"
        msg["Date"] = "Fri, 27 Nov 2026 10:00:00 +0000"
        msg.set_content(
            "FYI.\n\n---------- Forwarded message ---------\n"
            "From: Ann <ann@example.com>\nDate: Thu, Nov 26, 2026 at 8:15 AM\n"
            "Subject: Budget\nTo: Dana <d@example.com>\n\nNumbers attached.\n"
        )
        markdown = to_markdown(msg.as_bytes(), source_format="eml")

        assert _headings(markdown, 1) == ["Fwd: Budget"]


@pytest.mark.unit
class TestDates:
    @pytest.mark.parametrize(
        ("text", "expected"),
        [
            ("Monday, November 30, 2026 4:52 PM", datetime.datetime(2026, 11, 30, 16, 52)),
            ("Mon, Nov 30, 2026 at 10:31AM", datetime.datetime(2026, 11, 30, 10, 31)),
            ("Nov 23, 2026, at 18:18", datetime.datetime(2026, 11, 23, 18, 18)),
            ("Fri, Nov 27, 2026 05:22 PM", datetime.datetime(2026, 11, 27, 17, 22)),
            ("Thursday, 12 March 2026 12:05 am", datetime.datetime(2026, 3, 12, 0, 5)),
            ("Monday, November 30,<https://example.com/x> 2026 9:54 AM", datetime.datetime(2026, 11, 30, 9, 54)),
            ("2026-11-30 16:50", datetime.datetime(2026, 11, 30, 16, 50)),
            (
                "Sat, 21 Nov 2026 14:02:03 +0000",
                datetime.datetime(2026, 11, 21, 14, 2, 3, tzinfo=datetime.UTC),
            ),
        ],
    )
    def test_parse_loose_date(self, text: str, expected: datetime.datetime) -> None:
        assert parse_loose_date(text) == expected

    @pytest.mark.parametrize("text", ["", "garbage", "Someday 30 Nov 2026", "Mon, Foo 30, 2026"])
    def test_parse_loose_date_rejects(self, text: str) -> None:
        assert parse_loose_date(text) is None

    def test_parse_date_safely_keeps_pm(self) -> None:
        # parsedate_to_datetime drops "PM" and returned 01:00 for this.
        assert _parse_date_safely("Sunday, November 29, 2026 1:00 PM") == datetime.datetime(
            2026, 11, 29, 13, 0, tzinfo=datetime.UTC
        )

    def test_parse_date_safely_rfc2822_unchanged(self) -> None:
        assert _parse_date_safely("Tue, 01 Dec 2026 16:27:02 -0500") == datetime.datetime(
            2026, 12, 1, 21, 27, 2, tzinfo=datetime.UTC
        )


@pytest.mark.unit
class TestHelpers:
    @pytest.mark.parametrize(
        ("subject", "plain", "keep_forward"),
        [
            ("RE: FW: Project", "Project", "FW: Project"),
            ("Re[2]: AW: x", "x", "x"),
            ("Fwd: Budget", "Budget", "Fwd: Budget"),
            ("Report: Q3", "Report: Q3", "Report: Q3"),
        ],
    )
    def test_thread_subject(self, subject: str, plain: str, keep_forward: str) -> None:
        assert thread_subject(subject) == plain
        assert thread_subject(subject, keep_forward=True) == keep_forward

    def test_link_cleanup(self) -> None:
        text = (
            "a@b.com<mailto:a@b.com>; c@d.com<mailto:c@d.com> "
            "x.com<https://www.google.com/url?q=http://x.com&source=gmail&ust=1> "
            "here<https://example.com/y>"
        )
        assert clean_plain_text_links(text) == "a@b.com; c@d.com x.com here<https://example.com/y>"
