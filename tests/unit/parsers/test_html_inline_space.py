"""Whitespace between inline HTML elements."""

import pytest

from all2md import to_markdown


@pytest.mark.unit
class TestSpaceBetweenInlineElements:
    """Whitespace between two inline elements separates words; elsewhere it is source formatting."""

    @pytest.mark.parametrize(
        ("html", "expected"),
        [
            ("<p><b>a</b> <i>b</i></p>", "**a** *b*"),
            ("<p><span>AL</span> <span>35203</span></p>", "AL 35203"),
            ("<p><span><b>AL</b> </span> <span>35203</span></p>", "**AL** 35203"),
            ("<p><span>AL </span> <span>35203</span></p>", "AL 35203"),
            ("<p><span>AL</span><span> </span><span>35203</span></p>", "AL 35203"),
            ("<div><span>AL</span> <span> </span> <span>3</span></div>", "AL 3"),
            ("<p><b>a</b>\n<!-- note --> <i>b</i></p>", "**a** *b*"),
            ("<p><b>a</b><i>b</i></p>", "**a**_b_"),
            ("<div> <p>a</p> <b>x</b> <p>b</p> </div>", "a\n\n**x**\n\nb"),
            ("<p>a<br> <b>b</b></p>", "a  \n**b**"),
            ("<ul> <li>a</li> <li>b</li> </ul>", "* a\n* b"),
        ],
    )
    def test_space(self, html: str, expected: str) -> None:
        assert to_markdown(html.encode(), source_format="html").strip() == expected
