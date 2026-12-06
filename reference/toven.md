# Toven (KFC, Holy Cow and other restaurants)

- **Issuer:** each restaurant's company, e.g. HCBBJ Restaurantes (`HRE140310K75`) for Holy Cow
- **Portal:** each restaurant has its own site, e.g. https://holycow.teagradece.mx
- **Script:**
  [`toven.py`](../scripts/toven.py)

Toven makes systems for restaurants, and its invoicing portal, "Autofactura", is on the domain
teagradece.mx. It sends the emails from `no-reply@teagradece.mx`. The receipt prints the
restaurant's site and a "ticketID", e.g. `AB12CD-12345`, and its QR has a link to the receipt's
page, e.g. `https://holycow.teagradece.mx/ticket/12345/AB12CD`. In the link, the number after the
hyphen goes first, then the letters. The form for the ticketID has a reCAPTCHA on every site, so the
script opens the receipt's page instead.

## Known restaurants

These restaurants have a site with the same form for the ticketID. The script was tested only
with Holy Cow.

| Restaurant | Site (`--site`) |
|---|---|
| Bonanza | [`bonanza`](https://bonanza.teagradece.mx) |
| Holy Cow | [`holycow`](https://holycow.teagradece.mx) |
| KFC | [`kfc`](https://kfc.teagradece.mx) |
| Mesa Cortez | [`mesacortez`](https://mesacortez.teagradece.mx) |
| Mochomos | [`mochomos`](https://mochomos.teagradece.mx) |
| Tabu Sushi | [`tabusushi`](https://tabusushi.teagradece.mx) |

Dairy Queen's site (`dairyqueen`) asks for the branch, the date, the order number and the folio
instead of the ticketID, and the script doesn't support it.

## Where the data is on the receipt

| Script argument | On the receipt |
|---|---|
| `--site` | The site's name before `.teagradece.mx`, e.g. `holycow` |
| `--ticket` | `ticketID`, e.g. `AB12CD-12345` |

The portal doesn't ask for the date or the total. The receipt's page shows them, with the branch
and the folio, and the script prints them for the dry run.

## Flow

1. The receipt's page asks for the RFC, the Uso CFDI and the payment form. The payment form comes
   from the sale, and it offers only that one. The page hides each select and shows a menu in its
   place. "Continuar" goes to the next page, and doesn't issue the invoice yet.
2. A page asks for the name, the regime, the postal code and the email twice, with an optional
   address. It offers only the regimes that admit the use chosen before.
3. "Continuar" opens a dialog, "Favor de verificar sus datos antes de continuar", that shows the
   data again. Its "Sí, deseo continuar" issues the invoice.

## Known answers

| Message | Meaning |
|---|---|
| `La solicitud de facturación ha sido realizada con éxito. Tu factura ya fue generada y enviada a tu correo electrónico ...` | Issued. The page has links to the PDF and the XML. |
| `El ticket con identificador <ID> ya ha sido facturado, pero puede consultar su factura y otras en el siguiente botón.` | Already invoiced. |
| `Ocurrió un error. El Ticket proporcionado es inválido` | Not found, e.g. a wrong ticketID. |

## Limits

- **Deadline:** Holy Cow's receipt says "Tiene 2 dias para solicitar su factura".

## How the CFDI arrives

By email, "Solicitud de Factura", with **only the PDF**. The script saves the XML and the PDF from
the page that says the invoice was issued. For an already invoiced receipt, it saves them from
"Consultar Facturas" (`/consulta` on the restaurant's site), which asks only for the RFC and lists
its invoices with links to the PDF and the XML.
