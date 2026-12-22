Closes the pending tax (cash basis transition account) of customer invoices and
vendor bills that are cancelled with credit notes, including those in foreign
currency. It applies to every company that uses taxes based on payments (cash basis),
not only to Mexican ones.

Odoo does not create cash basis entries when an invoice is matched with a credit note. When
an invoice is matched with a credit note from the *Outstanding credits* widget, the
pending tax of both documents stays open, and the exchange difference remains in the
transition account. With this module:

- The invoice and the credit note get a cash basis entry each, both with the date and
  the exchange rate of the most recent document. The tax moved by one offsets the tax
  moved by the other, so nothing is left as pending nor as paid. When one of the
  documents is in the company currency, its amounts are the ones used. All the documents
  in the same currency that are reconciled at once share the date and the rate.
- When Odoo already matched the pending tax of both documents, as it does when it
  posts a reversal created from the invoice, no cash basis entries are created. If the
  documents are matched again later, the pending tax is included.
- The exchange difference of the pending tax uses the same gain or loss account as the
  exchange difference of the total, and stays matched with the tax it belongs to.
- Unreconciling the receivable or payable of an invoice and its reversal also releases
  their pending tax, in the same way as the payment widget does.
- When a document is matched as a draft and posted later, the cash basis entries of
  both documents and all their exchange differences are posted with it.
- Releasing several matches at once, as Odoo does when a reconciled document is edited in
  draft and posted again, no longer reverses the exchange difference of the pending tax
  twice.

The entries of regular payments are the ones of Odoo.

Known limits:

- When several invoices and credit notes have different taxes each (for example, VAT in
  one and VAT plus excise tax in another), reconcile all of them at once. If they are
  reconciled one by one, each match uses the exchange rate of its own documents, and a
  difference may remain between the paid tax accounts.
- When the invoice and the credit note are in different currencies and have several
  taxes, the total of paid tax is exact, but some cents of rounding may remain between
  one tax account and another.
- A credit note so small that its tax is rounded to zero in the currency of one of the
  documents (a few cents) may leave some cents of the company currency in the tax
  accounts.
