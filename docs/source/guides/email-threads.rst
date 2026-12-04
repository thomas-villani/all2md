Read an Email Thread
====================

Turn a saved email, with the replies quoted inside it, into a thread you can read, search or
hand to an LLM. Email needs no extra beyond the base install.

.. code-block:: bash

   all2md thread.eml

A reply chain comes out oldest message first, each message under a heading with its sender
and date, and the subject once at the top without its ``RE:``:

.. code-block:: markdown

   # Lease draft

   ## Priya Holloway — 11/30/26 09:00

   From: Priya Holloway \<priya@example.com>

   Can you review the attached lease draft today?

   ---

   ## Sam Lee — 11/30/26 14:15

   From: Sam Lee \<sam@example.com>

   Two changes from legal:

   * the term is 24 months
   * notice is 60 days

   ---

   ## Priya Holloway — 11/30/26 16:50

   From: Priya Holloway \<priya@example.com>
   To: Sam Lee \<sam@example.com>

   Approved. Please send the signed copy by **Friday**.

   ---

The quoted messages are found from what the mail client wrote around them: an ``On <date>,
<name> wrote:`` line, an Outlook ``From:`` / ``Sent:`` block, or an ``-----Original
Message-----`` line. When the email has an HTML body the messages are read from it, so each
keeps its formatting and its own signature.

Newest message first
--------------------

.. code-block:: bash

   all2md thread.eml --eml-sort-order desc

Show a repeated notice once
---------------------------

A confidentiality notice added to every reply appears once per message. To keep only its
first copy:

.. code-block:: bash

   all2md thread.eml --eml-collapse-boilerplate

Only a paragraph of at least 120 characters, repeated word for word, is dropped. Mailbox
files and Outlook messages have the same option, as ``--mbox-collapse-boilerplate`` and
``--outlook-collapse-boilerplate``.

Change the date format
----------------------

Dates are written month first, ``11/30/26 14:15``, by default. Give a pattern, or ask for
ISO 8601:

.. code-block:: bash

   all2md thread.eml --eml-date-strftime-pattern "%d %b %Y %H:%M"
   all2md thread.eml --eml-date-format-mode iso8601

The first gives ``30 Nov 2026 14:15``.

A quoted message's time is the one the mail client printed above it, in whatever time zone
that reader was in. The newest message's time comes from its own ``Date`` header. They are
not converted to one time zone, so two times in a thread can be hours apart from what the
order suggests. The order itself comes from where each message sits in the chain, not from
the times.

Save the attachments
--------------------

Attachments are listed by name under an ``Attachments`` heading. To write them out as
files:

.. code-block:: bash

   all2md message.eml --eml-attachment-mode save --eml-attachment-output-dir ./attachments

Search a thread, or a folder of them
------------------------------------

A match is labelled with the message it was found in:

.. code-block:: bash

   all2md grep -i "notice" thread.eml

.. code-block:: text

   thread.eml
     Sam Lee — 11/30/26 14:15:- notice is 60 days

Add ``-r`` and a folder to search every email in it. See :ref:`grep-command`.

Other switches
--------------

.. list-table::
   :header-rows: 1
   :widths: 45 55

   * - Option
     - Effect
   * - ``--eml-no-include-html-parts``
     - Read the plain-text body, when the HTML one splits the thread wrongly
   * - ``--eml-no-preserve-thread-structure``
     - One message with the replies left as quoted text inside it
   * - ``--eml-no-include-headers``
     - No ``From:`` and ``To:`` lines. This also removes each message's heading, so use it
       for a single message, not a thread

From Python
-----------

.. code-block:: python

   from all2md import EmlOptions, to_markdown

   markdown = to_markdown(
       "thread.eml",
       parser_options=EmlOptions(sort_order="desc", collapse_boilerplate=True),
   )
