# Odoo x JG University Hackathon 2027
# PashuMitra Pet Care & Veterinary Clinic Management System

Built on **Odoo 20** for the **Odoo x JG University Hackathon 2027** (Ahmedabad). PashuMitra replaces WhatsApp threads, desk registers, and paper vaccine booklets with one clinic, grooming, boarding, inventory, and GST billing platform.

## Clinic Capacity & Services
- **Staff & Facilities:** 3 vets, 4 groomers (including 1 senior groomer), 2 consultation rooms, 1 grooming bay, and 12 boarding kennels (8 dog, 4 cat).
- **Puppy Starter Pack (INR 4,500):** 3 core vaccinations, deworming, 2 vet check-ups, and 1 beginner bath.
- **Full Grooming Session (INR 1,500):** 60-minute bath, haircut, nail trim, and ear cleaning.
- **Annual Wellness Plan (INR 8,000 / year):** Unlimited general consultations, annual booster shots, and 10% off pharmacy items.
- **Pet Boarding (INR 900 / night):** Overnight stay with 2 meals, walks, and daily photo updates.

## Key Workflows Implemented
1. **Family & Digital Health Card (`pm.pet`, `pm.vaccine`):** Links multiple pets to one pet parent with breed, age, weight, allergies, temperament, vaccination certificates, photos, and automatic 7-day vaccine due-soon alerts.
2. **Conflict-Free Scheduling (`pm.appointment`, `pm.resource`):** Enforces 20-minute vet slots and 60-minute grooming slots, blocks double-booking of vets, groomers, and rooms, supports emergency walk-ins, and restricts anxious/reactive dogs to the senior groomer.
3. **Kennel Boarding & Daily Care (`pm.boarding`):** Separates the 8 dog kennels from the 4 cat kennels, blocks overlapping dates, tracks special diet, morning medication, 2 meals, walks, and daily photo updates, and splits billing into 50% advance and check-out balance.
4. **Pharmacy Stock & GST Billing (`pm.inventory`):** Deducts medicine and pet food stock when appointments complete, flags low-stock and 7-day expiry alerts, applies the 10% wellness plan pharmacy discount, supports UPI, Card, and Cash, and separates service subtotals from pharmacy subtotals with 18% GST.

## Project Structure
```text
odoo-jg-hackathon-2027/
├── .gitignore
├── README.md
└── migration_reference/
    ├── pahumitra_legacy_pm_models.py
└── hackathon_project/
    ├── __init__.py
    ├── __manifest__.py
    ├── models/
    │   ├── __init__.py
    │   └── pashumitra.py
    ├── security/
    │   └── ir.access.csv
    ├── data/
    │   └── demo.xml
    └── views/
        └── pashumitra_views.xml
