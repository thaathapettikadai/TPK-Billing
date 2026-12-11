# Billing Software Requirements & Prompt — Thaatha Petti Kadai

## Project Overview

Build a responsive billing software application for **Web, Desktop, and Mobile** using **Django**. The application should allow seamless product management, quick POS-style billing, instant PDF bill downloads, WhatsApp bill sharing, and automated profit/loss financial reporting.

## UI & Color Palette

Use the following color palette (Source: [Color Hunt](https://colorhunt.co/palette/d3eca7a1b57db3303019282f)) across the web/mobile UI and reports:

| Color Role | Hex Code | Suggested Usage |
| :--- | :--- | :--- |
| **Light Accent / Background Tint** | `#D3ECA7` | Subtle card highlights, active item selection, positive/profit badges |
| **Primary Brand / Secondary** | `#A1B57D` | Buttons, borders, secondary headers, chart accents |
| **Alert / Emphasis Accent** | `#B33030` | Delete/remove actions, loss indicators, important alerts, CTA highlights |
| **Dark Base / Text & Navigation** | `#19282F` | Top navigation bar, sidebar, primary headings, dark text |

```css
:root {
  --color-light-green: #D3ECA7;
  --color-sage-green: #A1B57D;
  --color-crimson-red: #B33030;
  --color-dark-slate: #19282F;
}
```

## Core Pages & Navigation

1. **Dashboard:** Overview of daily sales, profit/loss metrics, and recent activity.

2. **Billing Page (POS):** Interactive billing interface to create new bills quickly.

3. **Invoices:** History of all generated bills with options to view, download PDF, or resend via WhatsApp.

4. **Manage Customers:** Directory to view and manage customer details and purchase history.

5. **Manage Items:** Interface to add, edit, and remove products.

6. **Financial Reports:** Detailed analytics displaying weekly, monthly, and yearly profit/loss charts.

## Key Features

### 1. Product Management

* Add new products and remove existing products easily.

* Store pricing details to support automatic profit and loss calculations.

### 2. Billing Interface (POS)

* Display all available items directly on the billing screen.

* **Click-to-Add:** Clicking on any item immediately adds it to the current bill.

* **Quantity Controls:** Include increment (`+`) and decrement (`-`) buttons for each item in the bill.

* **Customer & Payment Details:** Gather the following information during billing:

  * Customer Name

  * Contact Number (Phone / WhatsApp)

  * Selected Items & Quantities

  * Total Amount

  * Mode of Payment (e.g., Cash, UPI, Card)

### 3. Branded Bill / Invoice Format

Every generated bill must feature the following branding at the top:

* **Brand Name:** Thaatha Petti Kadai

* **Website:** www.thaathapettikadai.com

* **Instagram & Facebook ID:** @thaathapettikadai

* **Contact Number:** 9840265829

### 4. Bill Output & Sharing

* **Immediate PDF Copy:** Generate a clean, downloadable PDF copy of the bill upon completion.

* **WhatsApp Integration:** Option to send the generated bill directly to the customer's WhatsApp number.

### 5. Profit & Loss Tracking & Analytics

* Store all transaction details to track **Profit and Loss** automatically.

* Visualize financial data using **Weekly, Monthly, and Yearly charts**.