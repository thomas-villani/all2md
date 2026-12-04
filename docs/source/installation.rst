Installation Guide
==================

This guide covers all installation methods for all2md, from basic setup to development environments.

Requirements
------------

* **Python 3.11.5 or later**
* pip (comes with Python)
* Optional: git (for development installation)

Quick Install
-------------

For most users, start with the basic installation:

.. code-block:: bash

   pip install all2md

The base install reads, with no extras:

* Markdown and plain text
* Source code and config files: 110+ extensions, including JSON, YAML, TOML and INI
* CSV/TSV
* Email (``.eml`` and ``.mbox``)
* Jupyter notebooks, AsciiDoc, BBCode, DokuWiki and man pages
* Legacy Word ``.doc`` and PowerPoint ``.ppt``
* ZIP and TAR archives (7Z and RAR need the ``archive`` extra)

It needs four small pure-Python packages: ``tomli-w``, ``pyyaml``, ``platformdirs`` and
``mistune``.

HTML parsing requires the ``html`` extra (see below). Images are handled as embedded
attachments inside other documents rather than as a standalone input format.

One-Click Install
-----------------

If you don't already manage Python environments, the one-click scripts are the
simplest path. Each script installs `uv <https://docs.astral.sh/uv/>`_ (if it
isn't already present) and then installs the ``all2md`` CLI as a uv-managed tool,
so the ``all2md`` command works from any terminal. Re-running a script upgrades an
existing install in place.

**macOS / Linux (bash or zsh):**

.. code-block:: bash

   curl -LsSf https://raw.githubusercontent.com/thomas-villani/all2md/main/scripts/install.sh | sh

**Windows (PowerShell):**

.. code-block:: powershell

   powershell -ExecutionPolicy Bypass -c "irm https://raw.githubusercontent.com/thomas-villani/all2md/main/scripts/install.ps1 | iex"

Both scripts install the ``all`` extra by default. To install a slimmer set,
download the script and pass a comma-separated extras list (use ``none`` for a
base-only install):

.. code-block:: bash

   # macOS / Linux
   sh install.sh pdf,docx,html
   sh install.sh none

.. code-block:: powershell

   # Windows
   .\install.ps1 -Extras "pdf,docx,html"
   .\install.ps1 -Extras none

To read a script before running it, open it on GitHub:
`install.sh <https://github.com/thomas-villani/all2md/blob/main/scripts/install.sh>`_ and
`install.ps1 <https://github.com/thomas-villani/all2md/blob/main/scripts/install.ps1>`_. After installation, open a new terminal
(so the updated ``PATH`` takes effect) and run ``all2md --help``.

Installing with uv
------------------

`uv <https://github.com/astral-sh/uv>`_ is a fast Python package installer and resolver. If you use ``uv``, you can install all2md as follows:

Basic Installation
~~~~~~~~~~~~~~~~~~

To add all2md to your current project:

.. code-block:: bash

   # Add to current project
   uv add all2md

   # Add with specific formats
   uv add "all2md[pdf,docx,html]"

   # Add with all formats
   uv add "all2md[all]"

This will automatically update your ``pyproject.toml`` and install the package.

Using uv with Virtual Environments
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

.. code-block:: bash

   # Create and activate virtual environment
   uv venv
   source .venv/bin/activate  # On Windows: .venv\Scripts\activate

   # Install all2md
   uv pip install "all2md[all]"

Project-based Installation
~~~~~~~~~~~~~~~~~~~~~~~~~~~

For projects using ``pyproject.toml``:

.. code-block:: bash

   # Add to your project
   uv add all2md

   # With specific extras
   uv add "all2md[pdf,docx,pptx]"

   # Sync dependencies
   uv sync

System-Level CLI Installation
------------------------------

For system-wide CLI access, you can install all2md globally. This makes the ``all2md`` command available from any directory.

Linux and macOS
~~~~~~~~~~~~~~~

**Using pip:**

.. code-block:: bash

   # Install globally (may require sudo)
   sudo pip install "all2md[all]"

   # Or install for current user only (no sudo required)
   pip install --user "all2md[all]"

   # Add user install location to PATH if needed
   echo 'export PATH="$HOME/.local/bin:$PATH"' >> ~/.bashrc
   source ~/.bashrc

**Using pipx (recommended):**

`pipx <https://pipx.pypa.io/>`_ installs Python CLI applications in isolated environments:

.. code-block:: bash

   # Install pipx first (if not already installed)
   python -m pip install --user pipx
   python -m pipx ensurepath

   # Install all2md with pipx
   pipx install "all2md[all]"

   # Verify installation
   all2md --version

**Using uv (recommended):**

.. code-block:: bash

   # Install uv first (if not already installed)
   curl -LsSf https://astral.sh/uv/install.sh | sh

   # Option 1: Install all2md globally (persistent)
   uv tool install "all2md[all]"

   # Option 2: Run without installing (ephemeral environment)
   uvx --from "all2md[all]" all2md document.pdf

   # Verify installation (for Option 1)
   all2md --version

The ephemeral approach (``uvx``) creates a temporary environment for each invocation, which is useful for one-off conversions without permanent installation. A bare ``uv tool install all2md`` or ``uvx all2md`` gets only the base install, which has no PDF or Word support; name the extras you need, as above.

Windows
~~~~~~~

**Using pip:**

.. code-block:: powershell

   # Install globally (may require admin)
   pip install "all2md[all]"

   # Or install for current user only
   pip install --user "all2md[all]"

**Using pipx (recommended):**

.. code-block:: powershell

   # Install pipx first
   python -m pip install --user pipx
   python -m pipx ensurepath

   # Install all2md with pipx
   pipx install "all2md[all]"

   # Verify installation
   all2md --version

**Using uv (recommended):**

.. code-block:: powershell

   # Install uv first
   powershell -ExecutionPolicy ByPass -c "irm https://astral.sh/uv/install.ps1 | iex"

   # Option 1: Install all2md globally (persistent)
   uv tool install "all2md[all]"

   # Option 2: Run without installing (ephemeral environment)
   uvx --from "all2md[all]" all2md document.pdf

   # Verify installation (for Option 1)
   all2md --version

The ephemeral approach (``uvx``) creates a temporary environment for each invocation, which is useful for one-off conversions without permanent installation. A bare ``uv tool install all2md`` or ``uvx all2md`` gets only the base install, which has no PDF or Word support; name the extras you need, as above.

**Using Scoop (alternative):**

.. code-block:: powershell

   # Install Scoop first (if not already installed)
   iwr -useb get.scoop.sh | iex

   # Install Python via Scoop
   scoop install python

   # Install all2md
   pip install "all2md[all]"

Why Use pipx or uv tool?
~~~~~~~~~~~~~~~~~~~~~~~~~

Both ``pipx`` and ``uv tool`` are superior to global pip installation because they:

* Install CLI tools in isolated environments (no dependency conflicts)
* Automatically manage PATH configuration
* Allow easy updates and uninstalls
* Prevent pollution of system Python environment

**Comparison:**

.. list-table::
   :header-rows: 1
   :widths: 20 25 25 30

   * - Method
     - Speed
     - Isolation
     - Best For
   * - ``pip`` (global)
     - Fast
     - None (system Python)
     - Quick testing, single tool
   * - ``pip --user``
     - Fast
     - User-level only
     - Single user systems
   * - ``pipx``
     - Moderate
     - Full isolation
     - Multiple CLI tools
   * - ``uv tool``
     - Very fast
     - Full isolation
     - Performance-critical, modern workflows

**Recommendation:** Use ``uv tool`` for best performance and modern tooling, or ``pipx`` for wider compatibility.

Optional Dependencies
---------------------

all2md uses optional dependencies to keep the base installation lightweight. Install only the formats you need:

PDF Support
~~~~~~~~~~~

.. code-block:: bash

   pip install "all2md[pdf]"

**Dependencies:** PyMuPDF

**Formats:** PDF documents with advanced table detection, image extraction, and text formatting

OCR for Scanned PDFs
~~~~~~~~~~~~~~~~~~~~~

Scanned or image-only PDFs need OCR to extract text. all2md ships two engines,
selected with ``OCROptions(engine=...)`` or ``--pdf-ocr-engine``:

.. code-block:: bash

   # Tesseract engine (default) — small Python wrapper, but needs the
   # Tesseract binary installed separately on your system.
   pip install "all2md[pdf,ocr]"

   # EasyOCR engine — no system binary required. Pulls in PyTorch (a large
   # download) and fetches recognition models on first use.
   pip install "all2md[pdf,ocr-easyocr]"

**Dependencies:** ``ocr`` → pytesseract, Pillow (plus the system Tesseract
binary); ``ocr-easyocr`` → easyocr, Pillow (PyTorch is pulled in transitively).

Enable OCR with ``--pdf-ocr-enabled`` (auto-detection runs in ``--pdf-ocr-mode
auto``). The Tesseract Python packages are part of the ``all`` extra (you must
still install the Tesseract binary yourself), but ``ocr-easyocr`` is **not** —
it pulls in PyTorch, so install it explicitly when you want the EasyOCR engine.

Word Documents
~~~~~~~~~~~~~~

.. code-block:: bash

   pip install "all2md[docx]"

**Dependencies:** python-docx

**Formats:** Microsoft Word .docx files with full formatting preservation

PowerPoint Presentations
~~~~~~~~~~~~~~~~~~~~~~~~~

.. code-block:: bash

   pip install "all2md[pptx]"

**Dependencies:** python-pptx

**Formats:** Microsoft PowerPoint .pptx files with slide-by-slide extraction

HTML Documents
~~~~~~~~~~~~~~

.. code-block:: bash

   pip install "all2md[html]"

**Dependencies:** BeautifulSoup4, chardet, httpx

**Formats:** HTML and MHTML files with intelligent content extraction

.. note::
   Readability-based article extraction is a separate extra. Install
   ``all2md[html_readability]`` (or ``all2md[all]``) to pull in ``readability-lxml``;
   the plain ``html`` extra does not include it.

Email Files
~~~~~~~~~~~

Email support is built into the base installation - no additional dependencies required.

**Dependencies:** Built-in Python email libraries

**Formats:** Email .eml files with attachment handling and chain detection

EPUB E-books
~~~~~~~~~~~~

.. code-block:: bash

   pip install "all2md[epub]"

**Dependencies:** ebooklib

**Formats:** EPUB e-book files with chapter extraction and metadata

RTF Documents
~~~~~~~~~~~~~

.. code-block:: bash

   pip install "all2md[rtf]"

**Dependencies:** pyth3, six

**Formats:** Rich Text Format files with formatting preservation

reStructuredText
~~~~~~~~~~~~~~~~

.. code-block:: bash

   pip install "all2md[rst]"

**Dependencies:** docutils

**Formats:** reStructuredText (.rst, .rest) files with full bidirectional support for Sphinx documentation

Org-Mode
~~~~~~~~

.. code-block:: bash

   pip install "all2md[org]"

**Dependencies:** orgparse

**Formats:** Org-Mode (.org) files with full bidirectional support for Emacs Org-Mode documents including TODO states, priorities, and tags

OpenAPI/Swagger
~~~~~~~~~~~~~~~

.. code-block:: bash

   pip install "all2md[openapi]"

**Dependencies:** PyYAML

**Formats:** OpenAPI 3.x and Swagger 2.0 specifications in YAML or JSON format for API documentation

OpenDocument Formats
~~~~~~~~~~~~~~~~~~~~~

.. code-block:: bash

   pip install "all2md[odf]"

**Dependencies:** odfpy

**Formats:** OpenDocument Text (.odt), Presentation (.odp), and Spreadsheet (.ods) files

**Features:** Full bidirectional support for ODT and ODP (both parsing and rendering)

Excel Spreadsheets
~~~~~~~~~~~~~~~~~~

.. code-block:: bash

   pip install "all2md[xlsx]"

**Dependencies:** openpyxl

**Formats:** Microsoft Excel .xlsx files with table and formatting preservation

**Note:** CSV and TSV files are supported in the base installation without additional dependencies.

Jupyter Notebooks
~~~~~~~~~~~~~~~~~

Jupyter Notebook support is built into the base installation - no additional dependencies required.

**Dependencies:** Built-in Python json libraries

**Formats:** Jupyter Notebook .ipynb files with code, output, and markdown cells

Standalone Window (view/edit)
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

The ``--window`` flag for ``all2md view`` and ``all2md edit`` opens the
preview/editor in a native OS window with no browser chrome. It needs the
``window`` extra:

.. code-block:: bash

   pip install "all2md[window]"

**Dependencies:** pywebview (pulls in platform-specific webview backends)

This extra is GUI-only and is intentionally **not** part of the ``all`` extra.
Without it, ``--window`` prints a hint and falls back to a normal browser tab.

Reading in the Terminal (rcat, read)
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

``rcat`` and ``--rich`` draw documents in the terminal with rich, from the
``cli_extras`` extra, which also brings progress bars and watch mode:

.. code-block:: bash

   pip install "all2md[cli_extras]"

The interactive viewer, ``all2md read`` (or ``rcat -i``), needs the ``tui``
extra, which installs `Wijjit <https://github.com/thomas-villani/wijjit>`_:

.. code-block:: bash

   pip install "all2md[tui]"

**Dependencies:** rich, wijjit

Combined Installations
----------------------

Install Multiple Formats
~~~~~~~~~~~~~~~~~~~~~~~~~

.. code-block:: bash

   # Common document formats
   pip install "all2md[pdf,docx,html]"

   # Office suite formats
   pip install "all2md[pdf,docx,pptx,xlsx]"

   # All supported formats
   pip install "all2md[all]"

All Dependencies
~~~~~~~~~~~~~~~~

The ``all`` extra pulls in nearly every optional runtime dependency (the exceptions are
listed below):

.. code-block:: bash

   pip install "all2md[all]"

This covers PDF, the Office formats (DOCX/PPTX/XLSX), OpenDocument, web/HTML
(including readability extraction), e-books (EPUB/FB2), RTF, reStructuredText,
Org, Outlook/MSG, wiki formats, LaTeX, OCR, document rendering, ranked search,
Jinja templates, the MCP server, archive extraction, and the terminal viewer.

**Note:** The ``eml`` and ``ipynb`` extras are not listed because these formats
use built-in Python libraries. ``all`` leaves out these extras; add any you need, as in
``pip install "all2md[all,chm]"``:

* ``pdf_layout`` (``pymupdf-layout``): its license is Polyform Noncommercial.
* ``ocr-easyocr`` (EasyOCR): it pulls in PyTorch, a large download. The default Tesseract
  OCR engine *is* in ``all``.
* ``search``: ``all`` includes keyword (BM25) search, but not the ``faiss-cpu`` and
  ``sentence-transformers`` packages that ``all2md search --vector`` needs.
* ``chm`` (``pychm``): it needs a C compiler on some platforms.
* ``sanitizer`` (``bleach``).
* ``window`` (``pywebview``): native windows for ``all2md view``.

Dependency Management
---------------------

all2md includes convenient command-line tools to manage optional dependencies after installation.

Check Dependencies
~~~~~~~~~~~~~~~~~~

Check which dependencies are currently installed:

.. code-block:: bash

   # Check all format dependencies
   all2md check-deps

   # Check specific format dependencies
   all2md check-deps pdf
   all2md check-deps docx

   # Check a feature that belongs to no single format
   all2md check-deps read    # all2md read / rcat -i (the tui extra)
   all2md check-deps mcp     # all2md mcp, the MCP server

After the formats, the report lists features: ``read`` (the interactive terminal
viewer), ``mcp`` (the MCP server), ``watch`` (``--watch``), ``chunk`` (exact token
counts) and ``search`` (``all2md search``). A missing feature names the extra that
installs it, such as ``pip install "all2md[tui]"``. The exit code reflects formats
only; asking for one feature exits 1 when it is missing.

Check and Install Dependencies
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

Check which dependencies are installed:

.. code-block:: bash

   # Check all dependencies
   all2md check-deps

   # Check dependencies for specific format
   all2md check-deps pdf

Install missing dependencies using pip:

.. code-block:: bash

   # Install all optional dependencies
   pip install "all2md[all]"

   # Install dependencies for specific format
   pip install "all2md[pdf]"
   pip install "all2md[docx]"

**Note:** ``all2md[all]`` installs the dependencies for nearly every format; see
`All Dependencies`_ for the few it leaves out.

Development Installation
------------------------

For contributors or advanced users who want to modify all2md:

Prerequisites
~~~~~~~~~~~~~

.. code-block:: bash

   # Install git if not already installed
   # On Ubuntu/Debian:
   sudo apt-get install git

   # On macOS (with Homebrew):
   brew install git

   # On Windows:
   # Download from https://git-scm.com/

Clone and Install
~~~~~~~~~~~~~~~~~

**Using pip:**

.. code-block:: bash

   # Clone the repository
   git clone https://github.com/thomas-villani/all2md.git
   cd all2md

   # Install in development mode with all dependencies
   pip install -e ".[dev,all]"

**Using uv (recommended for faster setup):**

.. code-block:: bash

   # Clone the repository
   git clone https://github.com/thomas-villani/all2md.git
   cd all2md

   # Create .venv with the package, every format and the dev tools
   uv sync --extra all --extra dev

This installs:

* The format dependencies in ``all``
* Development tools (pytest, mypy, ruff, sphinx)
* The package in "editable" mode (changes reflect immediately)

A plain ``uv sync`` installs only the base package, without the dev tools. Avoid
``uv sync --all-extras``: it also pulls in the noncommercial ``pymupdf-layout`` and PyTorch.

Development Dependencies
~~~~~~~~~~~~~~~~~~~~~~~~

The ``dev`` extra includes:

* **pytest** (>=9.1.1), with **pytest-cov** and **pytest-xdist** - Testing framework
* **mypy** (>=2.1.0) - Type checking
* **ruff** (pinned to one exact version so every run formats alike) - Linting and formatting
* **bandit** (>=1.9.4) - Security linting
* **sphinx** (>=9.0.4) and **sphinx-rtd-theme** (>=3.1.0) - Documentation build

The exact pins live in ``pyproject.toml`` under ``[project.optional-dependencies].dev``; that list is authoritative when the two disagree.

Virtual Environment Setup
--------------------------

It's recommended to use a virtual environment:

Using venv (Python 3.3+)
~~~~~~~~~~~~~~~~~~~~~~~~~

.. code-block:: bash

   # Create virtual environment
   python -m venv all2md-env

   # Activate it
   # On Windows:
   all2md-env\Scripts\activate

   # On macOS/Linux:
   source all2md-env/bin/activate

   # Install all2md
   pip install "all2md[all]"

   # Deactivate when done
   deactivate

Using conda
~~~~~~~~~~~

.. code-block:: bash

   # Create conda environment
   conda create -n all2md python=3.12
   conda activate all2md

   # Install all2md
   pip install "all2md[all]"

   # Deactivate when done
   conda deactivate

Verification
------------

Test your installation:

.. code-block:: python

   # Test basic functionality
   from all2md import to_markdown

   # Convert a Markdown string
   result = to_markdown("# Hello World", source_format="markdown")
   print(result)  # Should print: # Hello World

   # Check version
   import all2md
   print(all2md.__version__)

Command Line Test
~~~~~~~~~~~~~~~~~

.. code-block:: bash

   # Test CLI installation
   all2md --version

   # Convert from stdin ('-'); prints "# Test Document"
   echo "# Test Document" | all2md - --format markdown

Common Installation Issues
--------------------------

Missing Dependencies
~~~~~~~~~~~~~~~~~~~~

**Error:** ``PDF format requires the following packages: 'pymupdf>=...'``

**Solution:** Install PDF support: ``pip install "all2md[pdf]"``

**Error:** ``DOCX format requires the following packages: 'python-docx>=...'``

**Solution:** Install Word support: ``pip install "all2md[docx]"``

``all2md check-deps`` lists every format and whether its packages are installed, and
``all2md check-deps pdf`` checks one.

Python Version Issues
~~~~~~~~~~~~~~~~~~~~~

**Error:** ``ERROR: Package 'all2md' requires a different Python``

**Solution:** all2md requires Python 3.11.5 or later. Check your version:

.. code-block:: bash

   python --version

Install Python 3.11.5 or later from https://python.org or use pyenv:

.. code-block:: bash

   # Install pyenv (macOS)
   brew install pyenv

   # Install Python 3.12
   pyenv install 3.12.0
   pyenv global 3.12.0

Permission Errors
~~~~~~~~~~~~~~~~~

**Error:** ``ERROR: Could not install packages due to an EnvironmentError: [Errno 13] Permission denied``

**Solutions:**

1. Use a virtual environment (recommended):

   .. code-block:: bash

      python -m venv myenv
      source myenv/bin/activate  # On Windows: myenv\Scripts\activate
      pip install "all2md[all]"

2. Install for current user only:

   .. code-block:: bash

      pip install --user "all2md[all]"

Upgrade Installation
--------------------

To upgrade to the latest version:

.. code-block:: bash

   # Upgrade all2md and dependencies
   pip install --upgrade "all2md[all]"

   # Upgrade specific format dependencies
   pip install --upgrade "all2md[pdf,docx]"

Uninstall
---------

To completely remove all2md:

.. code-block:: bash

   pip uninstall all2md

   # Also remove optional dependencies if desired
   pip uninstall pymupdf python-docx python-pptx beautifulsoup4 ebooklib odfpy pyth3 httpx

System-Specific Notes
---------------------

Windows
~~~~~~~

* Use Command Prompt or PowerShell
* Python launcher: ``py -m pip install "all2md[all]"``
* Some dependencies may require Microsoft Visual C++ Build Tools

macOS
~~~~~

* Use Terminal
* May need to install Xcode Command Line Tools: ``xcode-select --install``
* Consider using Homebrew for Python: ``brew install python@3.12``

Linux
~~~~~

* Use terminal/shell
* Some distributions may need development packages:

  .. code-block:: bash

     # Ubuntu/Debian
     sudo apt-get install python3-dev build-essential

     # CentOS/RHEL
     sudo yum install python3-devel gcc

Docker Installation
-------------------

The repository ships a ``Dockerfile`` for the MCP server: it runs ``all2md-mcp`` over stdio
as a non-root user, reading and writing only ``/workspace``. Build it from a checkout:

.. code-block:: bash

   docker build -t all2md-mcp .
   docker run -i --rm -v "$PWD:/workspace" all2md-mcp

See :doc:`mcp` for its settings. For the command line, a minimal image:

.. code-block:: dockerfile

   FROM python:3.13-slim

   # Install all2md with all dependencies
   RUN pip install "all2md[all]"

   # Optional: Set working directory
   WORKDIR /app

   # Optional: Copy your documents
   # COPY ./documents /app/documents

   CMD ["bash"]

Build and run:

.. code-block:: bash

   # Build image
   docker build -t all2md .

   # Run interactively
   docker run -it --rm -v $(pwd):/app all2md

   # Convert a document
   docker run --rm -v $(pwd):/app all2md all2md document.pdf

Next Steps
----------

Once installed:

1. Try the :doc:`quickstart` guide
2. Read the :doc:`overview` to understand the architecture
3. Explore :doc:`formats` for format-specific examples
