# PashuMitra — Pet Care & Veterinary Clinic Management

Odoo 20 addon for pet profiles, veterinary and grooming appointments, medical records, vaccinations, boarding, clinic resources, pharmacy stock, and GST invoices.

## Addon structure

```text
hackathon_project/
├── __init__.py
├── __manifest__.py
├── models/
│   ├── __init__.py
│   ├── appointment.py
│   ├── boarding.py
│   ├── clinic_resource.py
│   ├── inherited_models.py
│   ├── invoice.py
│   ├── legacy_logic.py
│   ├── medical_record.py
│   └── pet.py
├── security/
│   ├── ir.access.csv
│   └── pashumitra_groups.xml
├── data/
│   ├── cron_reminders.xml
│   ├── demo.xml
│   └── invoice_sequence.xml
└── views/
    └── pashumitra_views.xml

database_backup/
└── hackathon_dev.zip       # Odoo 20 DB + filestore backup (with demo data)

migration_reference/
└── pashumitra_legacy_pm_models.py
```

## Features

- Pet profiles linked to pet parents, with species, breed, age, weight, allergies, temperament and documents.
- Vet and grooming appointments with staff/room overlap checks.
- Medical history, vaccination dates and scheduled reminders.
- Boarding reservations with species-matched kennels, overlap prevention, care tracking, GST, advance and balance.
- Pharmacy stock, wellness-plan pharmacy discount, GST invoices and payment tracking.
- Consultation rooms, grooming bays and dog/cat kennels.

## Security roles

- **PashuMitra Staff:** read, create and update clinic records; deletion is disabled.
- **PashuMitra Manager:** staff permissions plus deletion rights.

After installation, assign one of these groups to each internal user in Settings → Users & Companies → Users. The manager group implies staff permissions.

## Evaluator quick setup (exact demo database & images)

To get the exact same database, sample clinic data, customer/demo records, and profile pictures:

### Option A — Restore the included Odoo 20 backup (recommended)

1. Add this repository directory (`odoo-jg-hackathon-2027`) to your Odoo 20 `addons_path` and restart Odoo.
2. Open `http://localhost:8069/web/database/manager` → **Restore Database**.
3. Upload `database_backup/hackathon_dev.zip`, choose a database name (e.g. `hackathon_dev`), and click **Continue**.
   *(Or via CLI: `odoo-bin db -c /path/to/odoo.conf load hackathon_dev database_backup/hackathon_dev.zip`)*
4. Open `http://localhost:8069/` (or `/pashumitra`) for the public website, or `http://localhost:8069/web/login` for the backend.
5. Default administrator login: **`admin` / `admin`**. Assign **PashuMitra Staff** or **PashuMitra Manager** to your user under **Settings → Users & Companies → Users** to manage clinic records in the backend.

### Option B — Fresh install with demo data

1. Add this repository directory to your Odoo 20 `addons_path`.
2. Initialize a new database with demo data enabled:
   ```bash
   odoo-bin -c /path/to/odoo.conf -d hackathon_dev -i base,contacts,hr,product,mail,website,hackathon_project --with-demo --stop-after-init
   ```
   *(In Odoo 20, demo data is disabled by default unless `--with-demo` is passed.)*
3. Start Odoo and open `http://localhost:8069/` (frontend) or `http://localhost:8069/web/login` (backend, default login **`admin` / `admin`**).
4. Assign the appropriate PashuMitra group to each internal user.

## Install / upgrade

1. Copy the complete `hackathon_project` directory into an Odoo addons path.
2. Restart Odoo and update the Apps list.
3. Install PashuMitra, or click Upgrade if already installed.
4. Assign the correct PashuMitra group to each user.
5. Test in a disposable database before using real clinic data.

## Inventory rule

Stock is deducted when a draft invoice is confirmed. Completing an appointment records the visit and pet weight only; it does not deduct stock. This keeps stock deduction in one place and prevents accidental double deduction through both appointment and invoice workflows.

## Test status

Source-level changes have been prepared, but a live Odoo 20 installation, module upgrade and end-to-end test have not been run. Validate the addon in a disposable Odoo 20 database before production use.
