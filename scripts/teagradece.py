# /// script
# requires-python = ">=3.10"
# dependencies = ["playwright", "tomli; python_version < '3.11'"]
# ///
"""Invoice a restaurant receipt on teagradece.mx, e.g. Holy Cow's.

Each restaurant has its own site on teagradece.mx, e.g. holycow.teagradece.mx, and the
receipt prints it with the "ticketID", e.g. "AB12CD-12345". The receipt's QR has a link
to the receipt's page, https://holycow.teagradece.mx/ticket/12345/AB12CD. The script
opens that link, because the sites' form for the ticketID has a reCAPTCHA.

Usage:
    teagradece.py --site holycow --ticket AB12CD-12345 --uso G03 [--send]
"""

import sys

from portal import InvoicePortal, PortalDone, PortalError, pattern_argument


class Teagradece(InvoicePortal):
    name = "teagradece"
    url = "https://{site}.teagradece.mx/ticket/{number}/{code}"
    # For a wrong ticket, it opens its form for the ticketID with a red box, "Ocurrió un
    # error. El Ticket proporcionado es inválido".
    errors = [".ui.error.message"]
    receiver_fields = [
        "#receptor_rfc",
        "#receptor_razon_social",
        "#receptor_regimen_fiscal_id",
        "#receptor_zipcode",
        "#receptor_email",
        "#receptor_confirm_email",
    ]

    @classmethod
    def add_arguments(cls, parser):
        parser.add_argument(
            "--site",
            required=True,
            type=pattern_argument(pattern=r"[a-z0-9-]+", error="e.g. holycow"),
            help="the restaurant's site, before .teagradece.mx, e.g. holycow",
        )
        parser.add_argument(
            "--ticket",
            required=True,
            type=pattern_argument(
                pattern=r"[A-Za-z0-9]+-\d+", error="it should be like AB12CD-12345"
            ),
            help='"ticketID", e.g. AB12CD-12345',
        )

    def choose(self, selector, value, what):
        """Choose an option of a select, stopping when the portal doesn't offer it.

        The page hides each select and shows a menu in its place. Playwright selects the
        option of the hidden select with `force=True`, and the menu shows the change.
        """
        offered = self.option_values(selector)
        if value not in offered:
            raise PortalError(
                f"{what} {value} not offered; options: "
                f"{[option for option in offered if option]}"
            )
        self.page.select_option(selector, value, force=True)

    def fill_01_ticket(self):
        code, number = self.args.ticket.upper().split("-")
        self.page.goto(
            self.url.format(site=self.args.site, number=number, code=code),
            wait_until="networkidle",
            timeout=90000,
        )
        # For an invoiced receipt, it opens a page that says "El ticket que solicita ya
        # ha sido facturado", with a button to look up the invoices.
        invoiced_message = ":text('ya ha sido facturado')"
        self.wait_for_answer(f"#rfc, {invoiced_message}", errors=self.errors)
        if self.page.locator(invoiced_message).filter(visible=True).count():
            message = self.page.locator(invoiced_message).last.inner_text()
            print(f"already invoiced: {' '.join(message.split())}")
            self.download_invoiced_files(code)
            raise PortalDone("already invoiced")
        print(f"TICKET: {self.text('#js-form .ui.segment .grid')}")
        # Typing the RFC shows the uses for its kind of person, and the form sends the
        # one of the select it shows.
        self.page.locator("#rfc").press_sequentially(self.receiver.rfc)
        person_type = "fisica" if self.receiver.is_person else "moral"
        uses = f"#cfdi_option_{person_type}"
        self.choose(uses, self.args.uso, "Uso CFDI")
        print(f"payment form: {self.text('#payment_form >> xpath=..')}")
        self.show(["#rfc", uses], width=30)
        self.page.click("#js-form button[type=submit]")
        self.wait_for_answer("#receptor_rfc", errors=self.errors)

    def fill_02_receiver(self):
        rfc = self.page.input_value("#receptor_rfc")
        if rfc.upper() != self.receiver.rfc.upper():
            raise PortalError(f"the form has the RFC {rfc!r}")
        self.page.fill("#receptor_razon_social", self.receiver.name)
        # It only offers the regimes that admit the use chosen before.
        self.choose("#receptor_regimen_fiscal_id", self.regime(), "regime")
        self.page.fill("#receptor_zipcode", self.receiver.postal_code)
        self.page.fill("#receptor_email", self.args.email)
        self.page.fill("#receptor_confirm_email", self.args.email)
        self.show(self.receiver_fields, width=30)
        # "Continuar" only opens a dialog that shows the data again; its "Sí, deseo
        # continuar" issues the invoice.
        self.page.click("#js-form button[type=submit]")
        self.wait_for_answer(".ui.modal .approve", errors=self.errors)
        print(f"CONFIRMATION: {self.text('.ui.modal .content')}")

    def submit_01_invoice(self):
        with self.page.expect_navigation(timeout=120000):
            self.page.click(".ui.modal .approve")
        self.page.wait_for_load_state("networkidle")
        print(f"RESULT: {self.text()[:1200]}")
        # The page says "La solicitud de facturación ha sido realizada con éxito", with
        # links to the PDF and the XML. The email has only the PDF.
        self.download_files(self.page.locator("body"))

    def download_invoiced_files(self, code):
        """Save the XML and the PDF of an invoiced receipt from "Consultar Facturas".

        The page lists the invoices of an RFC, with the receipt's ticketID letters.
        """
        self.page.click(":text('Consultar Facturas')")
        self.page.fill("#rfc", self.receiver.rfc)
        self.page.click("button[type=submit]")
        invoice_row = f"tr:has-text('{code}')"
        self.wait_for_answer(invoice_row, errors=self.errors, timeout=30)
        self.download_files(self.page.locator(invoice_row).first)

    def download_files(self, scope):
        """Save the XML and the PDF from the links inside `scope`."""
        link_per_format = {
            "XML": "a[href*='format=xml']",
            "PDF": "a[href*='format=pdf']",
        }
        for file_format, link in link_per_format.items():
            with self.page.expect_download(timeout=60000) as download:
                scope.locator(link).click()
            path = self.out / download.value.suggested_filename
            download.value.save_as(path)
            print(f"{file_format}: {path}")


if __name__ == "__main__":
    sys.exit(Teagradece.main())
