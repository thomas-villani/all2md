"""Reply chains split on the HTML body's quote nesting, and collapsed boilerplate.

The fixture is a synthetic look-alike of an Outlook reply to a Gmail thread:
Outlook header divs, Gmail attribution lines followed by a blockquote, and a
notice each firm's mail server appends after everything the message quotes.
"""

from __future__ import annotations

from email.message import EmailMessage

import pytest

from all2md import to_markdown
from all2md.options import EmlOptions, MboxOptions
from all2md.parsers._eml_html_thread import split_html_thread
from all2md.parsers.mbox import MboxToAstConverter
from all2md.renderers.markdown import MarkdownRenderer

DASH = chr(0x2014)
NOTICE = (
    "Confidentiality Notice - The information in this message and any attachment is meant only for the person "
    "it is addressed to and may be privileged. If you received it in error, tell the sender and delete it. "
)
BORDER = 'style="border:none;border-top:solid #E1E1E1 1.0pt"'

HTML = f"""<html><body><div class="WordSection1">
<p>Bob,</p><p>Updated checklist attached.</p>
<table><tr><td><b>Dana Reyes</b></td></tr>
<tr><td><table><tr><td><p>Associate</p></td><td>&nbsp;</td><td><p>Example LLP</p></td></tr></table></td></tr>
<tr><td><img src="cid:image001.jpg@01AB"></td></tr></table>
<div {BORDER}><p><b>From:</b> Bob Lee &lt;<a href="mailto:bob@example.org">bob@example.org</a>&gt;<br>
<b>Sent:</b> Monday, November 30, 2026 4:52 PM<br><b>To:</b> Dana Reyes &lt;dana@example.com&gt;<br>
<b>Subject:</b> Re: Plan</p></div>
<p><span style="color:white">Got it, thanks for sending this over. On Mon, Nov 30, 2026 at 4:50PM Dana</span></p>
<p>Got it, thanks for sending this over.</p>
<p>On Mon, Nov 30, 2026 at 4:50 PM Dana Reyes &lt;<a href="mailto:dana@example.com">dana@example.com</a>&gt; wrote:</p>
<blockquote style="border-left:solid #CCC 1pt">
<p>Two points for you:</p><ol><li>Fees</li></ol><ol><ul><li>Answer about fees</li></ul></ol>
<blockquote><p>A passage quoted from the contract.</p></blockquote>
<div {BORDER}><p><b>From:</b> Bob Lee &lt;bob@example.org&gt;<br><b>Sent:</b> Saturday, November 28, 2026 9:05 AM<br>
<b>To:</b> Dana Reyes<br><b>Subject:</b> Plan</p></div>
<p>Can you send &lt;script&gt;alert(1)&lt;/script&gt; the tracker?</p>
<p>On Fri, Nov 27, 2026 at 8:00 AM Dana Reyes &lt;dana@example.com&gt; wrote:</p>
<blockquote><p>First message.</p></blockquote>
<p>{NOTICE}</p>
</blockquote>
</div><p>{NOTICE}</p></body></html>"""

PLAIN = "Updated checklist attached.\n\nOn Mon, Nov 30, 2026 at 4:50 PM Dana Reyes <dana@example.com> wrote:\n\n> Hi\n"


def _email(html: str = HTML, plain: str | None = PLAIN) -> EmailMessage:
    msg = EmailMessage()
    msg["From"] = "Dana Reyes <dana@example.com>"
    msg["To"] = "Bob Lee <bob@example.org>"
    msg["Subject"] = "RE: Plan"
    msg["Date"] = "Tue, 01 Dec 2026 15:00:00 +0000"
    if plain is None:
        msg.set_content(html, subtype="html")
    else:
        msg.set_content(plain)
        msg.add_alternative(html, subtype="html")
    return msg


def _convert(html: str = HTML, plain: str | None = PLAIN, **options) -> str:
    return to_markdown(_email(html, plain).as_bytes(), source_format="eml", parser_options=EmlOptions(**options))


def _messages(markdown: str) -> dict[str, str]:
    sections = markdown.split("\n## ")[1:]
    return {heading: body for heading, _, body in (section.partition("\n") for section in sections)}


@pytest.mark.unit
class TestHtmlThread:
    def test_every_message_in_order(self) -> None:
        assert list(_messages(_convert())) == [
            f"Dana Reyes {DASH} 11/27/26 08:00",
            f"Bob Lee {DASH} 11/28/26 09:05",
            f"Dana Reyes {DASH} 11/30/26 16:50",
            f"Bob Lee {DASH} 11/30/26 16:52",
            f"Dana Reyes {DASH} 12/01/26 15:00",
        ]

    def test_notice_stays_with_the_message_it_was_appended_to(self) -> None:
        owners = [heading for heading, body in _messages(_convert()).items() if "Confidentiality Notice" in body]

        assert owners == [f"Dana Reyes {DASH} 11/30/26 16:50", f"Dana Reyes {DASH} 12/01/26 15:00"]

    def test_outlook_answer_list_under_its_point(self) -> None:
        body = _messages(_convert())[f"Dana Reyes {DASH} 11/30/26 16:50"]

        assert "1. Fees\n" in body
        assert "\n   " in body.split("1. Fees", 1)[1].split("Answer about fees")[0]

    def test_writers_own_blockquote_kept(self) -> None:
        assert "> A passage quoted from the contract." in _messages(_convert())[f"Dana Reyes {DASH} 11/30/26 16:50"]

    def test_gmail_preview_dropped(self) -> None:
        assert _convert().count("Got it, thanks") == 1

    def test_signature_table_becomes_lines(self) -> None:
        body = _messages(_convert())[f"Dana Reyes {DASH} 12/01/26 15:00"]

        assert "|" not in body
        assert "Associate Example LLP" in body
        assert "cid:" not in body
        assert "image001.jpg" in body

    def test_literal_tag_text_stays_escaped(self) -> None:
        markdown = _convert()

        assert "alert(1)" in markdown
        assert "<script>" not in markdown.replace("\\<script>", "")

    def test_bottom_posted_reply_belongs_to_its_writer(self) -> None:
        html = (
            f"<p>Top.</p><div {BORDER}><p>From: Bob &lt;b@example.org&gt;<br>Sent: Monday, November 30, 2026 4:52 PM"
            "<br>Subject: Plan</p></div><p>On Mon, Nov 30, 2026 at 4:50 PM Dana &lt;d@example.com&gt; wrote:</p>"
            "<blockquote><p>Question?</p></blockquote><p>Answer below.</p>"
        )
        bodies = _messages(_convert(html))

        assert "Answer below." in bodies[f"Bob {DASH} 11/30/26 16:52"]
        assert "Question?" in bodies[f"Dana {DASH} 11/30/26 16:50"]

    def test_apple_mail_attribution_in_its_own_quote(self) -> None:
        html = (
            "<div>Yes.</div><div><blockquote type='cite'><div>On Nov 23, 2026, at 18:18, Dana &lt;d@example.com&gt; "
            "wrote:</div></blockquote></div><blockquote type='cite'><div><div>Ship it?</div></div></blockquote>"
        )
        bodies = _messages(_convert(html))

        assert "Ship it?" in bodies[f"Dana {DASH} 11/23/26 18:18"]
        assert "Yes." in bodies[f"Dana Reyes {DASH} 12/01/26 15:00"]

    def test_gmail_markup(self) -> None:
        html = (
            '<div dir="ltr">Yes.</div><br><div class="gmail_quote"><div dir="ltr" class="gmail_attr">On Mon, Nov 30, '
            '2026 at 4:50 PM Dana &lt;<a href="mailto:d@example.com">d@example.com</a>&gt; wrote:<br></div>'
            '<blockquote class="gmail_quote"><div dir="ltr">Ship it?</div></blockquote></div>'
        )
        bodies = _messages(_convert(html))

        assert "Ship it?" in bodies[f"Dana {DASH} 11/30/26 16:50"]


@pytest.mark.unit
class TestLinks:
    def test_client_links_removed_and_redirects_unwrapped(self) -> None:
        html = HTML.replace(
            "<p>First message.</p>",
            '<p><a href="https://www.google.com/maps/search/1+Main+St?entry=gmail&amp;source=g">1 Main St</a> '
            '<a href="tel:5550100">555-0100</a> '
            '<a href="https://www.google.com/url?q=http://example.net/x&amp;source=gmail">report</a> '
            '<a href="https://nam.safelinks.protection.outlook.com/?url=https%3A%2F%2Fexample.com%2Fdoc&amp;d=1">doc</a> '
            '<a href="https://www.google.com/url?q=javascript:alert(2)">bad</a></p>',
        )
        markdown = _convert(html)

        assert "google.com/maps" not in markdown
        assert "tel:" not in markdown
        assert "[report](http://example.net/x)" in markdown
        assert "[doc](https://example.com/doc)" in markdown
        assert "](javascript:" not in markdown


@pytest.mark.unit
class TestWhenHtmlIsUsed:
    def test_single_message_keeps_plain_text(self) -> None:
        assert "**bold**" not in _convert("<p>Some <b>bold</b> text</p>", "Some bold text")

    def test_plain_text_used_when_it_finds_more_messages(self) -> None:
        plain = (
            "Yes.\n\nOn Mon, Nov 30, 2026 at 4:50 PM Dana <d@example.com> wrote:\n> Two\n"
            "> On Sun, Nov 29, 2026 at 4:50 PM Bob <b@example.org> wrote:\n>> One\n"
        )
        html = (
            "<p>From html.</p><p>On Mon, Nov 30, 2026 at 4:50 PM Dana &lt;d@example.com&gt; wrote:</p>"
            "<blockquote><p>Two</p></blockquote>"
        )
        markdown = _convert(html, plain)

        assert len(_messages(markdown)) == 3
        assert "From html." not in markdown

    @pytest.mark.parametrize("option", [{"include_html_parts": False}, {"preserve_thread_structure": False}])
    def test_options_keep_plain_text(self, option: dict[str, bool]) -> None:
        assert "Confidentiality Notice" not in _convert(**option)

    def test_unconverted_html_only_email_is_left_alone(self) -> None:
        assert len(_messages(_convert(plain=None))) == 1

    def test_converted_html_only_email_is_split(self) -> None:
        assert len(_messages(_convert(plain=None, convert_html_to_markdown=True))) == 5

    def test_no_quoted_message_is_none(self) -> None:
        assert split_html_thread("<p>Hello</p><blockquote>mine</blockquote>", EmlOptions()) is None

    def test_very_deep_markup_does_not_raise(self) -> None:
        html = "<div>" * 5000 + "x" + "</div>" * 5000

        assert "Updated checklist" in _convert(html)


@pytest.mark.unit
class TestCollapseBoilerplate:
    def test_off_by_default(self) -> None:
        assert _convert().count("Confidentiality Notice") == 2

    def test_first_copy_kept(self) -> None:
        markdown = _convert(collapse_boilerplate=True)
        owners = [heading for heading, body in _messages(markdown).items() if "Confidentiality Notice" in body]

        assert owners == [f"Dana Reyes {DASH} 11/30/26 16:50"]

    def test_short_repeats_and_headers_kept(self) -> None:
        plain = "Thanks\n\nOn Mon, Nov 30, 2026 at 4:50 PM Dana <d@example.com> wrote:\n\n> Thanks\n"
        markdown = _convert("<p>x</p>", plain, collapse_boilerplate=True)

        assert markdown.count("\nThanks") == 2

    def test_mbox_collapses_across_messages(self, tmp_path) -> None:
        path = tmp_path / "box.mbox"
        body = b""
        for number in (1, 2):
            msg = _email("<p>x</p>", f"Message {number}\n\n{NOTICE}\n")
            body += b"From d@example.com Tue Dec 01 15:00:00 2026\n" + msg.as_bytes() + b"\n"
        path.write_bytes(body)

        def render(**options) -> str:
            return MarkdownRenderer().render_to_string(MboxToAstConverter(MboxOptions(**options)).parse(path))

        assert render().count("Confidentiality Notice") == 2
        collapsed = render(collapse_boilerplate=True)
        assert collapsed.count("Confidentiality Notice") == 1
        assert "Message 1" in collapsed
        assert "Message 2" in collapsed
