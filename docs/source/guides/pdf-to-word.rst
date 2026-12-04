PDF to an Editable Word Document
================================

Turn a PDF, such as a contract, a report or a form, into a Word document you can edit.

.. code-block:: bash

   pip install "all2md[pdf,docx]"
   all2md contract.pdf --out contract.docx

The ``.docx`` ending on ``--out`` is what selects Word.

The aim is a document that is easy to edit as well as one that looks right: text in ordinary
paragraphs with Word's own styles, not a page rebuilt out of text boxes. This works best on
PDFs that were exported from a word processor. A scanned PDF has to be read with OCR first,
see :ref:`pdf-ocr`.

What carries over
-----------------

.. list-table::
   :header-rows: 1
   :widths: 30 70

   * - In the PDF
     - In the Word document
   * - Paper size, orientation and margins
     - The same page setup, so an A4 lease or a landscape summary keeps its shape
   * - The body text's font, size and spacing
     - The ``Normal`` style
   * - Headings
     - ``Title`` and ``Heading 1`` to ``Heading 9``, in the font, size, weight and color the
       PDF printed them in, so the Navigation pane and tables of contents work
   * - Bullet and numbered lists
     - ``List Bullet`` and ``List Number``
   * - Tables drawn with lines or shading
     - Word tables. A table that continues on the next page is joined into one
   * - Footnotes
     - Real Word footnotes
   * - A header and footer repeated on every page
     - The document's Word header and footer, with live page-number fields
   * - A section that starts on a new page
     - "Page break before" on the paragraph that opens it

A heading is recognized by a larger font, by being set alone in bold at the size of the text
(``ARTICLE 5 INDEMNIFICATION``), or by being a numbered section title in bold at the head of
its clause (``5. Indemnification. The Company shall ...``).

Include pictures
----------------

Pictures and charts are left out by default, and the command says so:

.. code-block:: text

   Warning: 2 images were dropped, use `--attachment-mode base64` to include.

To carry them into the Word document:

.. code-block:: bash

   all2md report.pdf --out report.docx --attachment-mode base64

What to check
-------------

A PDF records where ink goes on a page, not what a document's parts are, so everything in
the table above is inferred. These are the places to look first:

- **Tables without lines.** A signature block, a key-terms table or a memo's ``To:`` /
  ``From:`` lines draw nothing for the converter to find. They arrive as lines of text.
- **Headings that look like the text around them.** A heading in the body's own font, size
  and weight is read as a paragraph. Headings found by bold alone all share one level.
- **Bold lead-ins.** A bold label at the head of a paragraph that is not a numbered section
  title, such as a defined term or ``Note:``, stays bold inside its paragraph. That is on
  purpose: most of them are not headings.
- **Footnotes.** Notes are found under the short rule a word processor draws above them.
  Notes set off some other way stay in the body at the foot of their page.
- **A one-page PDF's header and footer** stay in the text, because a line has to repeat
  across pages to be recognized as one.
- **Page count.** It can differ from the PDF's, for example when a font the PDF used is not
  installed and Word wraps the lines differently.

Check a result
--------------

Compare the text of the two files. ``No differences found.`` means every word arrived, in
order:

.. code-block:: bash

   all2md diff contract.pdf contract.docx

Read the structure the converter found, as Markdown, before opening Word. Headings are ``#``
lines, footnotes are ``[^1]``, and tables are drawn as tables:

.. code-block:: bash

   all2md contract.pdf | less

``all2md report contract.pdf`` gives a confidence score for the PDF's own reading, with the
signals behind it. See :doc:`../pdf`.

Use your own styles
-------------------

Give a ``.docx`` as a template to take its styles and page setup instead of the PDF's:

.. code-block:: bash

   all2md contract.pdf --out contract.docx --template-docx house.docx

The PDF's running header and footer still replace the template's. To keep the template's,
such as a letterhead, drop the PDF's:

.. code-block:: bash

   all2md contract.pdf --out contract.docx --template-docx house.docx        --pdf-auto-trim-headers-footers

See :doc:`markdown-to-docx` for how a template is used.

Turn a step off
---------------

Each inference has a switch, for the document it gets wrong:

.. list-table::
   :header-rows: 1
   :widths: 50 50

   * - Option
     - Effect
   * - ``--pdf-no-detect-footnotes``
     - Leave notes in the body, at the foot of their page
   * - ``--pdf-no-extract-running-headers-footers``
     - Leave running headers and footers in the body
   * - ``--pdf-no-keep-page-breaks``
     - Let the text flow on without page breaks
   * - ``--pdf-no-join-split-tables``
     - Keep a table that crosses a page break as two tables
   * - ``--pdf-no-header-use-font-weight``
     - Take headings from font size only, not from bold

To delete running headers and footers instead of keeping them, use
``--pdf-auto-trim-headers-footers``.

From Python
-----------

.. code-block:: python

   from all2md import PdfOptions, convert

   convert("contract.pdf", "contract.docx")

   # The same switches are options on the PDF parser.
   convert(
       "contract.pdf",
       "contract.docx",
       parser_options=PdfOptions(detect_footnotes=False),
   )

How well it works
-----------------

PDF to Word is measured on documents built in Word and exported to PDF, so the original
``.docx`` is the truth, with Word's own "open a PDF" import scored beside it. On 755 Word
documents written by other people, over 99% of the words come through in order, and 86% of
the footnotes become real footnotes, against 61% for Word's import. Tables are where most
remains to be done. The method, its limits and the dated readings are in
`benchmarks/pdfword <https://github.com/thomas-villani/all2md/tree/main/benchmarks/pdfword>`_.
