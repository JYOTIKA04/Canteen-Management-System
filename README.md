# Campus Canteen Pre-Order Management System

A full-stack, responsive web application built with **Python 3.14**, **Django 5.2**, **Bootstrap 5.3**, **JavaScript**, and **SQLite**.

Designed specifically for college campus environments to eliminate lunch break counter queues, automate food stock tracking, schedule pickup intervals, enable instant contactless QR code food collection, and provide live kitchen queue monitoring for students and canteen staff.

---

## 🌟 Upgraded Features

### 📲 1. Unique QR Code Generation & Handover Scanning
- **Dynamic Order QR Code:** Every order automatically generates a unique, scannable QR verification code (rendered via pure Python `qrcode` and Base64 PNG).
- **Express Counter Scanner (`/canteen/scanner/`):**
  - Canteen staff can use the integrated live device camera scanner (via `html5-qrcode`) or a handheld USB barcode/QR scanner.
  - Manual input fallback for typing the Token (`T-101`) or Reference (`ORD-...`).
  - Instant verification: marks order as `COMPLETED`, records collection timestamp, updates payment status, and displays student confirmation.

### ⏱️ 2. Live Queue Tracking & Dynamic Waiting Time
- **Real-Time Queue Position:** Displays the exact count of active orders ahead of the student in the kitchen queue.
- **Dynamic Waiting Time Calculation:** Dynamically computes estimated waiting time in minutes based on items cooking times and orders ahead.
- **Auto-Polling Widget:** Soft polls every 8 seconds on the order tracking page and alerts students with visual/audio indicators as soon as their meal is marked `READY`.

### 📦 3. Automatic Food Stock Management & Low-Stock Alerts
- **Portion Tracking:** Each dish has a real-time `stock_quantity` and `low_stock_threshold`.
- **Automatic Decrement on Checkout:** Stock is instantly decremented when an order is placed. If stock hits 0, the item automatically flips to `is_available = False` (Sold Out).
- **Automatic Stock Restoration on Cancellation:** If an order is cancelled, stock is automatically restored to the kitchen.
- **Staff Low-Stock Alerts:** Highlights items with low inventory (≤5 portions) on the dashboard banner with 1-click **"+ Restock (+20 / +50)"** buttons.

### ⭐ 4. Student Food Ratings & Reviews
- **5-Star Rating System:** Authenticated students can rate dishes (1 to 5 stars) and write comments regarding taste, temperature, and portions.
- **Live Averages:** Average star ratings (e.g., `★ 4.8 / 5.0`) and review counts display on food cards, detail pages, and menus.
- **Ratings Sorting:** Filter and sort dishes by "★ Highest Rated".

### 💰 5. Budget-Friendly Food Filters
- **One-Click Budget Pills:**
  - **Under ₹30:** Pocket-friendly snacks and cutting chai.
  - **Under ₹50:** Student favorites, iced teas, thick cold coffee, and sweets.
  - **Under ₹100:** Full meals, dosas, parathas, burgers, rolls, and momos.
- Seamlessly combines with dietary (Veg/Non-Veg/Egg/Drink) and category filters.

### 📅 6. Pickup Slot Booking with Capacity Control
- **Pre-Configured Campus Intervals:** e.g., *Morning Express (09:00 AM)*, *Lunch Rush (12:30 PM, 12:45 PM, 01:00 PM, 01:15 PM)*, *Evening Snacks (04:30 PM, 05:00 PM)*, plus *ASAP Prep*.
- **Capacity Controlled:** Each interval has a maximum pre-order limit (e.g., 10 orders) with real-time remaining spots display to prevent counter overcrowding.

### ❤️ 7. Favourite Food & 1-Click Reorder
- **Interactive Heart Toggle:** Students can favorite dishes directly from menu cards, search results, or detail pages.
- **"My Favourites" Section:** Dedicated page (`/favorites/`) and menu filter tab to quickly order saved dishes.
- **1-Click Reorder:** Instantly adds all items from any past order back to the tray.

### 📊 8. Improved Admin Dashboard & Sales Analytics
- **Live Kitchen Display System (KDS):** Kanban queue for *New/Accepted*, *Cooking*, and *Ready at Counter*.
- **Critical Low-Stock Inventory Alerts:** Real-time banner of depleted/low items with restock actions.
- **Popular Food Items:** Visual volume bars showing the top 5 to 8 most ordered dishes and sales contributions.
- **Sales Analytics:** Today's revenue, lifetime volume, payment breakdown (Campus Wallet vs. UPI vs. Cash), and recent handovers.

---

## 🛠️ Technology Stack

| Component | Technology |
|---|---|
| **Backend** | Python 3.14, Django 5.2 |
| **Database** | SQLite3 with Django ORM |
| **Frontend** | HTML5, CSS3, Bootstrap 5.3, Bootstrap Icons |
| **QR Code Engine** | `qrcode` (Python), Base64 PNG inline rendering, `html5-qrcode` (Scanner) |
| **Typography** | Outfit & Plus Jakarta Sans (Google Fonts) |
| **Design Palette** | Warm Orange (`#f25c05`), Dark Charcoal (`#0d2b45`, `#1a1e24`), Clean White |

---

## 🔑 Default Demo Accounts

| Role | Username | Password | Purpose |
|---|---|---|---|
| **Canteen Staff / Admin** | `admin` | `admin123` | Kitchen KDS, QR Scanner, Stock Restock, Analytics & Django Admin |
| **College Student** | `student` | `student123` | Student: Rahul Sharma (`CS-2024-042`) with pre-loaded Campus Wallet |
| **New Student Sign-Up** | *(Register)* | *(Any)* | Receives **₹500.00** welcome credit in Campus Wallet |

---

## 🚀 Running the System

```powershell
# 1. Run migrations
python manage.py makemigrations
python manage.py migrate

# 2. Seed database with menu, stock, pickup slots, reviews & demo orders
python manage.py seed_data

# 3. Start development server
python manage.py runserver
```

Visit in browser:
- **Student Portal:** `http://127.0.0.1:8000/`
- **Menu & Budget Filters:** `http://127.0.0.1:8000/menu/`
- **Staff KDS Dashboard:** `http://127.0.0.1:8000/canteen/`
- **Counter QR Scanner:** `http://127.0.0.1:8000/canteen/scanner/`
- **Django Admin:** `http://127.0.0.1:8000/admin/`

---

## 🧪 Automated Test Suite

Run the full automated test suite:
```powershell
python manage.py test
```
Covers:
- QR Code generation and camera/token scan verification
- Live queue tracking and estimated wait time calculation
- Automatic stock decrement on checkout and restoration on cancellation
- Budget filtering (₹30, ₹50, ₹100)
- Student reviews and rating computations
- Favourites toggle and pickup slot booking
- Staff portal permissions, order status updates, and restock actions
