#  Copyright (c) 2025 Tom Villani, Ph.D.
#
# tests/unit/test_html_ast.py
"""Unit tests for HTML to AST converter.

Tests cover:
- HTML element to AST node conversion
- Nested structure handling
- HTML-specific features (title extraction, dangerous elements)
- Table parsing with various header configurations
- Link and image sanitization
- Code block language detection

"""

import pytest

from all2md.ast import (
    BlockQuote,
    Code,
    CodeBlock,
    Document,
    Emphasis,
    Heading,
    Image,
    LineBreak,
    Link,
    List,
    ListItem,
    Paragraph,
    Strong,
    Table,
    Text,
    ThematicBreak,
    Underline,
)
from all2md.options import HtmlOptions
from all2md.parsers.html import HtmlToAstConverter


@pytest.mark.unit
class TestBasicElements:
    """Tests for basic HTML element conversion."""

    def test_simple_paragraph(self) -> None:
        """Test converting a simple paragraph."""
        html = "<p>Hello world</p>"
        converter = HtmlToAstConverter()
        doc = converter.convert_to_ast(html)

        assert isinstance(doc, Document)
        assert len(doc.children) == 1
        assert isinstance(doc.children[0], Paragraph)
        para = doc.children[0]
        assert len(para.content) == 1
        assert isinstance(para.content[0], Text)
        assert para.content[0].content == "Hello world"

    def test_multiple_paragraphs(self) -> None:
        """Test converting multiple paragraphs."""
        html = "<p>First</p><p>Second</p><p>Third</p>"
        converter = HtmlToAstConverter()
        doc = converter.convert_to_ast(html)

        assert len(doc.children) == 3
        assert all(isinstance(child, Paragraph) for child in doc.children)

    def test_headings_h1_to_h6(self) -> None:
        """Test converting all heading levels."""
        html = "<h1>H1</h1><h2>H2</h2><h3>H3</h3><h4>H4</h4><h5>H5</h5><h6>H6</h6>"
        converter = HtmlToAstConverter()
        doc = converter.convert_to_ast(html)

        assert len(doc.children) == 6
        for i, child in enumerate(doc.children):
            assert isinstance(child, Heading)
            assert child.level == i + 1
            assert isinstance(child.content[0], Text)
            assert child.content[0].content == f"H{i + 1}"

    def test_thematic_break(self) -> None:
        """Test converting horizontal rule."""
        html = "<p>Before</p><hr><p>After</p>"
        converter = HtmlToAstConverter()
        doc = converter.convert_to_ast(html)

        assert len(doc.children) == 3
        assert isinstance(doc.children[0], Paragraph)
        assert isinstance(doc.children[1], ThematicBreak)
        assert isinstance(doc.children[2], Paragraph)

    def test_line_break(self) -> None:
        """Test converting br element."""
        html = "<p>Line 1<br>Line 2</p>"
        converter = HtmlToAstConverter()
        doc = converter.convert_to_ast(html)

        assert isinstance(doc.children[0], Paragraph)
        para = doc.children[0]
        assert len(para.content) == 3
        assert isinstance(para.content[0], Text)
        assert isinstance(para.content[1], LineBreak)
        assert isinstance(para.content[2], Text)
        assert para.content[1].soft is False


@pytest.mark.unit
class TestInlineFormatting:
    """Tests for inline formatting elements."""

    def test_strong_and_bold(self) -> None:
        """Test converting strong and b elements."""
        html = "<p><strong>Strong</strong> and <b>Bold</b></p>"
        converter = HtmlToAstConverter()
        doc = converter.convert_to_ast(html)

        assert isinstance(doc.children[0], Paragraph)
        para = doc.children[0]
        assert isinstance(para.content[0], Strong)
        assert isinstance(para.content[2], Strong)

    def test_emphasis_and_italic(self) -> None:
        """Test converting em and i elements."""
        html = "<p><em>Emphasis</em> and <i>Italic</i></p>"
        converter = HtmlToAstConverter()
        doc = converter.convert_to_ast(html)

        assert isinstance(doc.children[0], Paragraph)
        para = doc.children[0]
        assert isinstance(para.content[0], Emphasis)
        assert isinstance(para.content[2], Emphasis)

    def test_underline(self) -> None:
        """Test converting u element."""
        html = "<p><u>Underlined</u></p>"
        converter = HtmlToAstConverter()
        doc = converter.convert_to_ast(html)

        assert isinstance(doc.children[0], Paragraph)
        para = doc.children[0]
        assert isinstance(para.content[0], Underline)
        assert isinstance(para.content[0].content[0], Text)
        assert para.content[0].content[0].content == "Underlined"

    def test_inline_code(self) -> None:
        """Test converting inline code element."""
        html = "<p>Use <code>print()</code> function</p>"
        converter = HtmlToAstConverter()
        doc = converter.convert_to_ast(html)

        assert isinstance(doc.children[0], Paragraph)
        para = doc.children[0]
        assert isinstance(para.content[1], Code)
        assert para.content[1].content == "print()"

    def test_nested_formatting(self) -> None:
        """Test nested inline formatting."""
        html = "<p><strong><em>Bold italic</em></strong></p>"
        converter = HtmlToAstConverter()
        doc = converter.convert_to_ast(html)

        assert isinstance(doc.children[0], Paragraph)
        para = doc.children[0]
        assert isinstance(para.content[0], Strong)
        strong = para.content[0]
        assert isinstance(strong.content[0], Emphasis)
        em = strong.content[0]
        assert isinstance(em.content[0], Text)
        assert em.content[0].content == "Bold italic"


@pytest.mark.unit
class TestLinks:
    """Tests for link conversion."""

    def test_simple_link(self) -> None:
        """Test converting a simple link."""
        html = '<a href="https://example.com">Example</a>'
        converter = HtmlToAstConverter()
        doc = converter.convert_to_ast(html)

        # Link should be in a paragraph (or directly in doc)
        if isinstance(doc.children[0], Link):
            link = doc.children[0]
        else:
            assert isinstance(doc.children[0], Paragraph)
            assert isinstance(doc.children[0].content[0], Link)
            link = doc.children[0].content[0]
        assert link.url == "https://example.com"
        assert isinstance(link.content[0], Text)
        assert link.content[0].content == "Example"
        assert link.title is None

    def test_link_with_title(self) -> None:
        """Test converting a link with title attribute."""
        html = '<a href="https://example.com" title="Example Site">Link</a>'
        converter = HtmlToAstConverter()
        doc = converter.convert_to_ast(html)

        if isinstance(doc.children[0], Link):
            link = doc.children[0]
        else:
            assert isinstance(doc.children[0], Paragraph)
            assert isinstance(doc.children[0].content[0], Link)
            link = doc.children[0].content[0]
        assert link.title == "Example Site"

    def test_link_sanitization_javascript(self) -> None:
        """Test that javascript: URLs are sanitized."""
        html = "<a href=\"javascript:alert('xss')\">Click</a>"
        converter = HtmlToAstConverter()
        doc = converter.convert_to_ast(html)

        if isinstance(doc.children[0], Link):
            link = doc.children[0]
        else:
            assert isinstance(doc.children[0], Paragraph)
            assert isinstance(doc.children[0].content[0], Link)
            link = doc.children[0].content[0]
        assert link.url == ""

    def test_link_sanitization_data_scheme(self) -> None:
        """Test that data: URLs are sanitized."""
        html = '<a href="data:text/html,<script>alert(1)</script>">Click</a>'
        converter = HtmlToAstConverter()
        doc = converter.convert_to_ast(html)

        if isinstance(doc.children[0], Link):
            link = doc.children[0]
        else:
            assert isinstance(doc.children[0], Paragraph)
            assert isinstance(doc.children[0].content[0], Link)
            link = doc.children[0].content[0]
        assert link.url == ""

    def test_link_relative_url_preserved(self) -> None:
        """Test that relative URLs are preserved."""
        html = '<a href="/page.html">Page</a>'
        converter = HtmlToAstConverter()
        doc = converter.convert_to_ast(html)

        if isinstance(doc.children[0], Link):
            link = doc.children[0]
        else:
            assert isinstance(doc.children[0], Paragraph)
            assert isinstance(doc.children[0].content[0], Link)
            link = doc.children[0].content[0]
        assert link.url == "/page.html"


@pytest.mark.unit
class TestImages:
    """Tests for image conversion."""

    def test_simple_image(self) -> None:
        """Test converting a simple image."""
        html = '<img src="image.png" alt="An image">'
        converter = HtmlToAstConverter()
        doc = converter.convert_to_ast(html)

        if isinstance(doc.children[0], Image):
            img = doc.children[0]
        else:
            assert isinstance(doc.children[0], Paragraph)
            assert isinstance(doc.children[0].content[0], Image)
            img = doc.children[0].content[0]
        assert img.url == "image.png"
        assert img.alt_text == "An image"
        assert img.title is None

    def test_image_with_title(self) -> None:
        """Test converting an image with title."""
        html = '<img src="photo.jpg" alt="Photo" title="My Photo">'
        converter = HtmlToAstConverter()
        doc = converter.convert_to_ast(html)

        if isinstance(doc.children[0], Image):
            img = doc.children[0]
        else:
            assert isinstance(doc.children[0], Paragraph)
            assert isinstance(doc.children[0].content[0], Image)
            img = doc.children[0].content[0]
        assert img.title == "My Photo"


@pytest.mark.unit
class TestLists:
    """Tests for list conversion."""

    def test_simple_unordered_list(self) -> None:
        """Test converting an unordered list."""
        html = "<ul><li>Item 1</li><li>Item 2</li><li>Item 3</li></ul>"
        converter = HtmlToAstConverter()
        doc = converter.convert_to_ast(html)

        assert len(doc.children) == 1
        list_node = doc.children[0]
        assert isinstance(list_node, List)
        assert list_node.ordered is False
        assert len(list_node.items) == 3

        for i, item in enumerate(list_node.items):
            assert isinstance(item, ListItem)
            assert len(item.children) == 1
            assert isinstance(item.children[0], Paragraph)
            assert isinstance(item.children[0].content[0], Text)
            assert item.children[0].content[0].content == f"Item {i + 1}"

    def test_simple_ordered_list(self) -> None:
        """Test converting an ordered list."""
        html = "<ol><li>First</li><li>Second</li></ol>"
        converter = HtmlToAstConverter()
        doc = converter.convert_to_ast(html)

        list_node = doc.children[0]
        assert isinstance(list_node, List)
        assert list_node.ordered is True
        assert len(list_node.items) == 2
        # No explicit start attribute defaults to 1.
        assert list_node.start == 1

    def test_ordered_list_preserves_start_attribute(self) -> None:
        """<ol start="N"> must keep N instead of resetting numbering to 1."""
        converter = HtmlToAstConverter()

        list_node = converter.convert_to_ast('<ol start="3"><li>three</li><li>four</li></ol>').children[0]
        assert isinstance(list_node, List)
        assert list_node.ordered is True
        assert list_node.start == 3

        list_node = converter.convert_to_ast('<ol start="5"><li>a</li></ol>').children[0]
        assert list_node.start == 5

    def test_ordered_list_invalid_start_falls_back_to_one(self) -> None:
        """A non-numeric start attribute must not crash; it defaults to 1."""
        converter = HtmlToAstConverter()
        list_node = converter.convert_to_ast('<ol start="notnum"><li>x</li></ol>').children[0]
        assert isinstance(list_node, List)
        assert list_node.start == 1

    def test_unordered_list_ignores_start_attribute(self) -> None:
        """A start attribute on <ul> is meaningless and stays at the default."""
        converter = HtmlToAstConverter()
        list_node = converter.convert_to_ast('<ul start="4"><li>x</li></ul>').children[0]
        assert isinstance(list_node, List)
        assert list_node.ordered is False
        assert list_node.start == 1

    def test_ordered_list_start_survives_markdown_html_markdown(self) -> None:
        """The start value must survive a Markdown -> HTML -> Markdown roundtrip."""
        from all2md import convert
        from all2md.options import MarkdownRendererOptions

        opts = MarkdownRendererOptions(flavor="gfm")
        html = convert("3. three\n4. four", source_format="markdown", target_format="html")
        back = convert(html, source_format="html", target_format="markdown", renderer_options=opts)
        assert back.strip().splitlines()[0].startswith("3.")

    def test_nested_list(self) -> None:
        """Test converting nested lists."""
        html = """
        <ul>
            <li>Item 1
                <ul>
                    <li>Nested 1</li>
                    <li>Nested 2</li>
                </ul>
            </li>
            <li>Item 2</li>
        </ul>
        """
        converter = HtmlToAstConverter()
        doc = converter.convert_to_ast(html)

        assert isinstance(doc.children[0], List)
        outer_list = doc.children[0]
        assert len(outer_list.items) == 2

        first_item = outer_list.items[0]
        # First item should have paragraph and nested list
        assert len(first_item.children) == 2
        assert isinstance(first_item.children[0], Paragraph)
        assert isinstance(first_item.children[1], List)

        nested_list = first_item.children[1]
        assert nested_list.ordered is False
        assert len(nested_list.items) == 2

    def test_loose_item_not_double_wrapped(self) -> None:
        """A loose <li><p>x</p></li> must not nest a Paragraph inside a Paragraph (#72)."""
        converter = HtmlToAstConverter()
        loose = converter.convert_to_ast("<ul><li><p>x</p></li></ul>")

        item = loose.children[0].items[0]
        assert len(item.children) == 1
        para = item.children[0]
        assert isinstance(para, Paragraph)
        # The paragraph holds inline content directly, not another Paragraph.
        assert isinstance(para.content[0], Text)
        assert para.content[0].content == "x"

    def test_loose_and_tight_items_agree(self) -> None:
        """A loose item and its tight equivalent produce identical AST (#72)."""
        converter = HtmlToAstConverter()
        tight = converter.convert_to_ast("<ul><li>x</li></ul>")
        loose = converter.convert_to_ast("<ul><li><p>x</p></li></ul>")
        assert tight == loose

    def test_loose_multi_paragraph_item(self) -> None:
        """Multiple block paragraphs in one <li> are adopted as separate Paragraphs (#72)."""
        converter = HtmlToAstConverter()
        doc = converter.convert_to_ast("<ul><li><p>x</p><p>y</p></li></ul>")

        item = doc.children[0].items[0]
        assert len(item.children) == 2
        assert all(isinstance(child, Paragraph) for child in item.children)
        assert item.children[0].content[0].content == "x"
        assert item.children[1].content[0].content == "y"


@pytest.mark.unit
class TestCodeBlocks:
    """Tests for code block conversion."""

    def test_simple_pre_element(self) -> None:
        """Test converting a pre element."""
        html = "<pre>code line 1\ncode line 2</pre>"
        converter = HtmlToAstConverter()
        doc = converter.convert_to_ast(html)

        assert len(doc.children) == 1
        code_block = doc.children[0]
        assert isinstance(code_block, CodeBlock)
        assert "code line 1" in code_block.content
        assert "code line 2" in code_block.content
        assert code_block.language is None

    def test_code_block_with_language_class(self) -> None:
        """Test extracting language from class attribute."""
        html = '<pre class="language-python"><code>print("hello")</code></pre>'
        converter = HtmlToAstConverter()
        doc = converter.convert_to_ast(html)

        assert isinstance(doc.children[0], CodeBlock)
        code_block = doc.children[0]
        assert code_block.language == "python"

    def test_code_block_with_lang_prefix(self) -> None:
        """Test extracting language from lang- prefix."""
        html = '<pre class="lang-javascript"><code>console.log("test")</code></pre>'
        converter = HtmlToAstConverter()
        doc = converter.convert_to_ast(html)

        assert isinstance(doc.children[0], CodeBlock)
        code_block = doc.children[0]
        assert code_block.language == "javascript"

    def test_code_block_with_data_lang(self) -> None:
        """Test extracting language from data-lang attribute."""
        html = '<pre data-lang="rust"><code>fn main() {}</code></pre>'
        converter = HtmlToAstConverter()
        doc = converter.convert_to_ast(html)

        assert isinstance(doc.children[0], CodeBlock)
        code_block = doc.children[0]
        assert code_block.language == "rust"

    def test_code_block_html_entity_decoding(self) -> None:
        """Test that HTML entities are decoded in code blocks."""
        html = "<pre>&lt;div&gt;&amp;&lt;/div&gt;</pre>"
        converter = HtmlToAstConverter()
        doc = converter.convert_to_ast(html)

        assert isinstance(doc.children[0], CodeBlock)
        code_block = doc.children[0]
        assert "<div>&</div>" in code_block.content


@pytest.mark.unit
class TestBlockQuotes:
    """Tests for blockquote conversion."""

    def test_simple_blockquote(self) -> None:
        """Test converting a simple blockquote."""
        html = "<blockquote><p>Quoted text</p></blockquote>"
        converter = HtmlToAstConverter()
        doc = converter.convert_to_ast(html)

        assert len(doc.children) == 1
        quote = doc.children[0]
        assert isinstance(quote, BlockQuote)
        assert len(quote.children) == 1
        assert isinstance(quote.children[0], Paragraph)

    def test_blockquote_with_multiple_paragraphs(self) -> None:
        """Test blockquote with multiple paragraphs."""
        html = "<blockquote><p>Para 1</p><p>Para 2</p></blockquote>"
        converter = HtmlToAstConverter()
        doc = converter.convert_to_ast(html)

        assert isinstance(doc.children[0], BlockQuote)
        quote = doc.children[0]
        assert len(quote.children) == 2
        assert all(isinstance(child, Paragraph) for child in quote.children)


@pytest.mark.unit
class TestTables:
    """Tests for table conversion."""

    def test_table_with_thead(self) -> None:
        """Test table with explicit thead element."""
        html = """
        <table>
            <thead>
                <tr><th>Name</th><th>Age</th></tr>
            </thead>
            <tbody>
                <tr><td>Alice</td><td>30</td></tr>
                <tr><td>Bob</td><td>25</td></tr>
            </tbody>
        </table>
        """
        converter = HtmlToAstConverter()
        doc = converter.convert_to_ast(html)

        table = doc.children[0]
        assert isinstance(table, Table)
        assert table.header is not None
        assert table.header.is_header is True
        assert len(table.header.cells) == 2
        assert len(table.rows) == 2

    def test_table_cell_colspan_rowspan_alignment(self) -> None:
        """Test table cells preserve colspan, rowspan, and alignment attributes."""
        html = """
        <table>
            <thead>
                <tr><th colspan="2" rowspan="3" align="center">Header Spanned</th></tr>
            </thead>
            <tbody>
                <tr><td colspan="4" rowspan="5" align="right">Data Spanned</td></tr>
            </tbody>
        </table>
        """
        converter = HtmlToAstConverter()
        doc = converter.convert_to_ast(html)

        table = doc.children[0]
        assert isinstance(table, Table)
        assert table.header is not None
        header_cell = table.header.cells[0]
        assert header_cell.colspan == 2
        assert header_cell.rowspan == 3
        assert header_cell.alignment == "center"

        row_cell = table.rows[0].cells[0]
        assert row_cell.colspan == 4
        assert row_cell.rowspan == 5
        assert row_cell.alignment == "right"

    def test_empty_tr_without_cells_skipped(self) -> None:
        """Empty <tr></tr> must not become a 0-cell header row."""
        converter = HtmlToAstConverter()
        doc = converter.convert_to_ast("<table><tr></tr></table>")

        assert isinstance(doc.children[0], Table)
        table = doc.children[0]
        assert table.header is None
        assert table.rows == []

        doc_td = converter.convert_to_ast("<table><tr><td></td></tr></table>")
        assert isinstance(doc_td.children[0], Table)
        table_td = doc_td.children[0]
        assert table_td.header is not None
        assert len(table_td.header.cells) == 1
        assert table_td.rows == []

    def test_table_without_thead_but_with_th(self) -> None:
        """Test table with th elements but no thead."""
        html = """
        <table>
            <tr><th>Column 1</th><th>Column 2</th></tr>
            <tr><td>Data 1</td><td>Data 2</td></tr>
        </table>
        """
        converter = HtmlToAstConverter()
        doc = converter.convert_to_ast(html)

        assert isinstance(doc.children[0], Table)
        table = doc.children[0]
        assert table.header is not None
        assert len(table.header.cells) == 2
        assert len(table.rows) == 1

    def test_table_with_caption(self) -> None:
        """Test table with caption element."""
        html = """
        <table>
            <caption>Table Caption</caption>
            <tr><th>Header</th></tr>
            <tr><td>Data</td></tr>
        </table>
        """
        converter = HtmlToAstConverter()
        doc = converter.convert_to_ast(html)

        assert isinstance(doc.children[0], Table)
        table = doc.children[0]
        assert table.caption == "Table Caption"

    def test_table_alignment_detection(self) -> None:
        """Test detecting table cell alignment."""
        html = """
        <table>
            <tr>
                <th align="left">Left</th>
                <th align="center">Center</th>
                <th align="right">Right</th>
            </tr>
            <tr>
                <td>A</td><td>B</td><td>C</td>
            </tr>
        </table>
        """
        converter = HtmlToAstConverter()
        doc = converter.convert_to_ast(html)

        assert isinstance(doc.children[0], Table)
        table = doc.children[0]
        assert len(table.alignments) == 3
        assert table.alignments[0] == "left"
        assert table.alignments[1] == "center"
        assert table.alignments[2] == "right"

    def test_table_alignment_from_style(self) -> None:
        """Test detecting alignment from CSS style attribute."""
        html = """
        <table>
            <tr>
                <th style="text-align: center">Centered</th>
            </tr>
            <tr><td>Data</td></tr>
        </table>
        """
        converter = HtmlToAstConverter()
        doc = converter.convert_to_ast(html)

        assert isinstance(doc.children[0], Table)
        table = doc.children[0]
        assert table.alignments[0] == "center"


@pytest.mark.unit
class TestHtmlOptions:
    """Tests for HtmlOptions configuration."""

    def test_title_extraction_enabled(self) -> None:
        """Test extracting title when option is enabled."""
        html = "<html><head><title>Page Title</title></head><body><p>Content</p></body></html>"
        options = HtmlOptions(extract_title=True)
        converter = HtmlToAstConverter(options)
        doc = converter.convert_to_ast(html)

        # First child should be heading with title
        assert len(doc.children) >= 1
        assert isinstance(doc.children[0], Heading)
        assert doc.children[0].level == 1
        assert isinstance(doc.children[0].content[0], Text)
        assert doc.children[0].content[0].content == "Page Title"

    def test_title_extraction_disabled(self) -> None:
        """Test not extracting title when option is disabled."""
        html = "<html><head><title>Page Title</title></head><body><p>Content</p></body></html>"
        options = HtmlOptions(extract_title=False)
        converter = HtmlToAstConverter(options)
        doc = converter.convert_to_ast(html)

        # Should not have title heading
        # First child should be paragraph
        if len(doc.children) > 0:
            if isinstance(doc.children[0], Heading):
                # If there is a heading, it shouldn't be "Page Title"
                if len(doc.children[0].content) > 0 and isinstance(doc.children[0].content[0], Text):
                    assert doc.children[0].content[0].content != "Page Title"

    def test_strip_dangerous_elements(self) -> None:
        """Test stripping script and style tags."""
        html = """
        <html>
            <head><style>body { color: red; }</style></head>
            <body>
                <p>Safe content</p>
                <script>alert('danger')</script>
                <p>More content</p>
            </body>
        </html>
        """
        options = HtmlOptions(strip_dangerous_elements=True)
        converter = HtmlToAstConverter(options)
        doc = converter.convert_to_ast(html)

        # Check that script/style content is not in the AST
        # This is indirect - we verify by rendering and checking output
        # For this test, we just verify the doc was created without errors
        assert isinstance(doc, Document)
        # Verify we have the safe paragraphs
        paragraphs = [child for child in doc.children if isinstance(child, Paragraph)]
        assert len(paragraphs) >= 1

    def test_inline_script_dropped_by_default(self) -> None:
        """Inline script nodes should be ignored even without sanitization enabled."""
        html = """
        <html>
            <body>
                <p>Hello</p>
                <script>console.log('hi');</script>
                <p>World</p>
            </body>
        </html>
        """
        converter = HtmlToAstConverter()
        doc = converter.convert_to_ast(html)

        # We should only get the textual content from the paragraphs
        assert len(doc.children) == 2
        assert all(isinstance(child, Paragraph) for child in doc.children)
        paragraph_text = [
            "".join(text.content for text in child.content if isinstance(text, Text)) for child in doc.children
        ]
        assert "console.log" not in " ".join(paragraph_text)

    def test_allowed_attributes_global_allowlist(self) -> None:
        """Test global attribute allowlist removes unwanted attributes."""
        html = '<div class="container" id="main" data-value="test" onclick="alert()">Content</div>'
        options = HtmlOptions(allowed_attributes=("class", "id"))
        converter = HtmlToAstConverter(options)
        doc = converter.convert_to_ast(html)

        # The document should be created successfully
        assert isinstance(doc, Document)
        # Verify we have content (indirect test - attributes are filtered during DOM processing)
        assert len(doc.children) >= 1

    def test_allowed_attributes_per_element_allowlist(self) -> None:
        """Test per-element attribute allowlist with different rules for different elements."""
        html = """
        <div class="container" id="main" style="color: red;">
            <img src="image.png" alt="test" onclick="alert()" class="img-class">
            <a href="/link" title="Link" class="link-class" onclick="alert()">Link</a>
        </div>
        """
        options = HtmlOptions(
            allowed_attributes={"div": ("class", "id"), "img": ("src", "alt", "title"), "a": ("href", "title")}
        )
        converter = HtmlToAstConverter(options)
        doc = converter.convert_to_ast(html)

        # The document should be created successfully
        assert isinstance(doc, Document)
        # Verify the structure is maintained
        assert len(doc.children) >= 1

    def test_allowed_attributes_empty_allowlist_for_element(self) -> None:
        """Test that elements not in per-element allowlist have all attributes removed."""
        html = '<div class="container"><span id="test" data-value="x">Content</span></div>'
        options = HtmlOptions(
            allowed_attributes={
                "div": ("class",),
                # span not in allowlist, so all its attributes should be removed
            }
        )
        converter = HtmlToAstConverter(options)
        doc = converter.convert_to_ast(html)

        # Document should be created successfully
        assert isinstance(doc, Document)
        assert len(doc.children) >= 1


@pytest.mark.unit
class TestEdgeCases:
    """Tests for edge cases and special scenarios."""

    def test_empty_html(self) -> None:
        """Test converting empty HTML."""
        html = ""
        converter = HtmlToAstConverter()
        doc = converter.convert_to_ast(html)

        assert isinstance(doc, Document)
        assert len(doc.children) == 0

    def test_whitespace_only(self) -> None:
        """Test converting whitespace-only content."""
        html = "   \n\n   \t   "
        converter = HtmlToAstConverter()
        doc = converter.convert_to_ast(html)

        assert isinstance(doc, Document)
        # Should have no children or only empty elements
        # This depends on BeautifulSoup parsing

    def test_unknown_elements(self) -> None:
        """Test handling unknown HTML elements."""
        html = "<custom-element>Content</custom-element>"
        converter = HtmlToAstConverter()
        doc = converter.convert_to_ast(html)

        # Should process children even if element is unknown
        assert isinstance(doc, Document)

    def test_malformed_html(self) -> None:
        """Test handling malformed HTML."""
        html = "<p>Unclosed paragraph<div>Div inside p</p></div>"
        converter = HtmlToAstConverter()
        # BeautifulSoup should handle this gracefully
        doc = converter.convert_to_ast(html)

        assert isinstance(doc, Document)

    def test_html_comments_ignored(self) -> None:
        """Test that HTML comments are ignored."""
        html = "<p>Text<!-- comment -->More text</p>"
        converter = HtmlToAstConverter()
        doc = converter.convert_to_ast(html)

        para = doc.children[0]
        # Comments should not appear in text content
        # This depends on BeautifulSoup's NavigableString handling
        assert isinstance(para, Paragraph)

    def test_div_as_paragraph(self) -> None:
        """Test that div elements are treated as paragraphs."""
        html = "<div>This is a div</div>"
        converter = HtmlToAstConverter()
        doc = converter.convert_to_ast(html)

        assert len(doc.children) == 1
        # Div should create a paragraph-like structure
        assert isinstance(doc.children[0], Paragraph)

    def test_loose_leading_text_becomes_paragraph(self) -> None:
        """Bare text directly under <body>, before any block element, is not dropped."""
        html = "<html><body>Loose text at top. <p>In a paragraph.</p></body></html>"
        converter = HtmlToAstConverter()
        doc = converter.convert_to_ast(html)

        assert len(doc.children) == 2
        assert isinstance(doc.children[0], Paragraph)
        assert doc.children[0].content[0].content == "Loose text at top. "
        assert isinstance(doc.children[1], Paragraph)
        assert doc.children[1].content[0].content == "In a paragraph."

    def test_loose_trailing_text_becomes_paragraph(self) -> None:
        """Bare text directly under <body>, after a block element, is not dropped."""
        html = "<html><body><p>In a paragraph.</p>Trailing loose text.</body></html>"
        converter = HtmlToAstConverter()
        doc = converter.convert_to_ast(html)

        assert len(doc.children) == 2
        assert isinstance(doc.children[0], Paragraph)
        assert doc.children[0].content[0].content == "In a paragraph."
        assert isinstance(doc.children[1], Paragraph)
        assert doc.children[1].content[0].content == "Trailing loose text."

    def test_pure_fragment_with_inline_markup_keeps_all_content(self) -> None:
        """A body-less fragment mixing bare text and inline tags is not discarded.

        Regression test for a bug where the top-level walk only processed Tag
        children of <body>/root and silently dropped every NavigableString, so
        this fragment parsed to a Document containing only the Strong('bold')
        node with all surrounding plain text deleted.
        """
        html = "Just plain text with <b>bold</b> inside"
        converter = HtmlToAstConverter()
        doc = converter.convert_to_ast(html)

        assert len(doc.children) == 1
        para = doc.children[0]
        assert isinstance(para, Paragraph)
        # Loose text before and after the inline tag must form ONE paragraph together
        # with the inline element, not separate fragments.
        assert len(para.content) == 3
        assert isinstance(para.content[0], Text)
        assert para.content[0].content == "Just plain text with "
        assert isinstance(para.content[1], Strong)
        assert para.content[1].content[0].content == "bold"
        assert isinstance(para.content[2], Text)
        assert para.content[2].content == " inside"

    def test_whitespace_only_text_between_blocks_produces_no_paragraph(self) -> None:
        """Whitespace-only text nodes between block elements must not become paragraphs."""
        html = "<p>A</p>\n  \n<p>B</p>"
        converter = HtmlToAstConverter()
        doc = converter.convert_to_ast(html)

        assert len(doc.children) == 2
        assert all(isinstance(child, Paragraph) for child in doc.children)
        assert doc.children[0].content[0].content == "A"
        assert doc.children[1].content[0].content == "B"


@pytest.mark.unit
class TestNetworkOptionsForwarding:
    """Tests that image downloads honor every NetworkFetchOptions field."""

    def test_download_forwards_network_options_and_caches_limiter(self, monkeypatch) -> None:
        """_download_image_data passes network options and reuses one rate limiter."""
        from all2md.options.common import NetworkFetchOptions

        calls = []

        def fake_fetch(*, url, network_options, max_size_bytes, rate_limiter):
            calls.append({"url": url, "network_options": network_options, "rate_limiter": rate_limiter})
            return b"imagebytes"

        monkeypatch.setattr("all2md.parsers.html.fetch_image_with_network_options", fake_fetch)

        network = NetworkFetchOptions(
            allow_remote_fetch=True,
            allowed_hosts=["cdn.example.com"],
            max_requests_per_second=4.0,
            max_concurrent_requests=3,
        )
        converter = HtmlToAstConverter(HtmlOptions(network=network))

        assert converter._download_image_data("https://cdn.example.com/a.png") == b"imagebytes"
        assert converter._download_image_data("https://cdn.example.com/b.png") == b"imagebytes"

        assert len(calls) == 2
        assert calls[0]["network_options"] is converter.options.network
        limiter = calls[0]["rate_limiter"]
        assert limiter is not None
        assert limiter.max_requests_per_second == 4.0
        assert limiter.max_concurrent == 3
        # Same limiter instance reused across downloads
        assert calls[1]["rate_limiter"] is limiter


@pytest.mark.unit
class TestListDirectlyInList:
    """A list put directly in a list, as Word and Outlook write sub-bullets, is kept."""

    @pytest.mark.parametrize(
        ("html", "expected"),
        [
            ("<ol><li>one</li><ul><li>answer</li></ul><li>two</li></ol>", "1. one\n   - answer\n2. two"),
            ("<ol><li>one</li><ol><ul><li>answer</li></ul></ol></ol>", None),
            ("<ul><ul><li>answer</li></ul></ul>", None),
            ("<ul><li>one</li><p>answer</p></ul>", None),
        ],
    )
    def test_content_kept(self, html: str, expected: str | None) -> None:
        from all2md import to_markdown

        markdown = to_markdown(html.encode(), source_format="html")
        assert "answer" in markdown
        if expected is not None:
            assert markdown.strip() == expected

    def test_comment_and_whitespace_in_list_add_nothing(self) -> None:
        from all2md import to_markdown

        html = b"<ul>\n<!-- note -->\n<li>one</li>\n<!-- note -->\n<li>two</li>\n</ul>"
        assert to_markdown(html, source_format="html").split() == ["*", "one", "*", "two"]
