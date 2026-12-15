"""Generate the minimalist, formal project presentation.

Run:  python make_ppt.py
Output: Clinic_Appointment_Booking_System_Presentation.pptx
"""
import os

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.util import Inches, Pt

# ----- palette -------------------------------------------------------------- #
FONT = "Calibri"
NAVY = RGBColor(0x14, 0x21, 0x3D)
INK = RGBColor(0x26, 0x2B, 0x33)
MUTED = RGBColor(0x6B, 0x72, 0x80)
ACCENT = RGBColor(0x2E, 0x5E, 0x8C)
ACCENT_SOFT = RGBColor(0xE8, 0xEF, 0xF6)
LIGHT = RGBColor(0xF3, 0xF5, 0xF8)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)
LINE = RGBColor(0xE3, 0xE7, 0xEC)

# ----- geometry ------------------------------------------------------------- #
SLIDE_W = Inches(13.333)
SLIDE_H = Inches(7.5)
M = Inches(0.72)
INNER_W = Inches(13.333 - 1.44)


def blank(prs):
    return prs.slides.add_slide(prs.slide_layouts[6])


def add_text(slide, text, left, top, width, height, size, color, bold=False,
             align=PP_ALIGN.LEFT, anchor=MSO_ANCHOR.TOP, font=FONT, italic=False,
             line_spacing=None):
    box = slide.shapes.add_textbox(left, top, width, height)
    tf = box.text_frame
    tf.word_wrap = True
    tf.margin_left = 0
    tf.margin_right = 0
    tf.margin_top = 0
    tf.margin_bottom = 0
    tf.vertical_anchor = anchor
    p = tf.paragraphs[0]
    p.alignment = align
    if line_spacing:
        p.line_spacing = line_spacing
    run = p.add_run()
    run.text = text
    run.font.name = font
    run.font.size = Pt(size)
    run.font.bold = bold
    run.font.italic = italic
    run.font.color.rgb = color
    return box


def add_rule(slide, left, top, width, color, height=Pt(2)):
    shp = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, left, top, width, height)
    shp.fill.solid()
    shp.fill.fore_color.rgb = color
    shp.line.fill.background()
    shp.shadow.inherit = False
    return shp


def add_rect(slide, left, top, width, height, fill=WHITE, line=None, radius=True):
    shape_type = MSO_SHAPE.ROUNDED_RECTANGLE if radius else MSO_SHAPE.RECTANGLE
    shp = slide.shapes.add_shape(shape_type, left, top, width, height)
    shp.fill.solid()
    shp.fill.fore_color.rgb = fill
    if line is None:
        shp.line.fill.background()
    else:
        shp.line.color.rgb = line
        shp.line.width = Pt(1)
    shp.shadow.inherit = False
    return shp


def add_bullets(slide, items, left, top, width, height, size=17, color=INK,
                space=9):
    box = slide.shapes.add_textbox(left, top, width, height)
    tf = box.text_frame
    tf.word_wrap = True
    tf.margin_left = 0
    tf.margin_right = 0
    tf.margin_top = 0
    tf.margin_bottom = 0
    first = True
    for item in items:
        text, level = item if isinstance(item, tuple) else (item, 0)
        p = tf.paragraphs[0] if first else tf.add_paragraph()
        first = False
        p.level = level
        glyph = "\u2022" if level == 0 else "\u2013"
        g = p.add_run()
        g.text = ("    " if level else "") + glyph + "  "
        g.font.name = FONT
        g.font.size = Pt(size if level == 0 else size - 2)
        g.font.bold = level == 0
        g.font.color.rgb = ACCENT if level == 0 else MUTED
        r = p.add_run()
        r.text = text
        r.font.name = FONT
        r.font.size = Pt(size if level == 0 else size - 2)
        r.font.color.rgb = color if level == 0 else MUTED
        p.space_after = Pt(space if level == 0 else 4)
    return box


def add_numbered(slide, items, left, top, width, size=16, row_gap=16):
    box = slide.shapes.add_textbox(left, top, width, Inches(5.0))
    tf = box.text_frame
    tf.word_wrap = True
    tf.margin_left = 0
    tf.margin_top = 0
    first = True
    for num, text in items:
        p = tf.paragraphs[0] if first else tf.add_paragraph()
        first = False
        n = p.add_run()
        n.text = f"{num}   "
        n.font.name = FONT
        n.font.size = Pt(size)
        n.font.bold = True
        n.font.color.rgb = ACCENT
        r = p.add_run()
        r.text = text
        r.font.name = FONT
        r.font.size = Pt(size)
        r.font.color.rgb = INK
        p.space_after = Pt(row_gap)
    return box


def content_slide(prs, title, kicker="", page=None):
    slide = blank(prs)
    if kicker:
        add_text(slide, kicker.upper(), M, Inches(0.4), INNER_W, Inches(0.3), 11,
                 ACCENT, bold=True)
    add_text(slide, title, M, Inches(0.66), INNER_W, Inches(0.7), 28, NAVY, bold=True)
    add_rule(slide, M, Inches(1.36), Inches(1.5), ACCENT, Pt(3))
    add_rule(slide, M + Inches(1.62), Inches(1.37), INNER_W - Inches(1.62), LINE, Pt(1))
    footer(slide, page)
    return slide


def footer(slide, page):
    if page is None:
        return
    add_rule(slide, M, Inches(6.97), INNER_W, LINE, Pt(1))
    add_text(slide, "Clinic Appointment Booking System", M, Inches(7.04), Inches(8),
             Inches(0.3), 9, MUTED)
    add_text(slide, str(page), M + INNER_W - Inches(0.5), Inches(7.04), Inches(0.5),
             Inches(0.3), 9, MUTED, align=PP_ALIGN.RIGHT)


def add_table(slide, data, left, top, width, col_widths, header_size=13,
              body_size=12.5, row_height=Inches(0.42)):
    rows, cols = len(data), len(data[0])
    height = row_height * rows
    shape = slide.shapes.add_table(rows, cols, left, top, width, height)
    table = shape.table
    table.first_row = True
    table.horz_banding = False
    for i, cw in enumerate(col_widths):
        table.columns[i].width = cw
    for r in range(rows):
        table.rows[r].height = row_height
        for c in range(cols):
            cell = table.cell(r, c)
            cell.text = ""
            tf = cell.text_frame
            tf.word_wrap = True
            p = tf.paragraphs[0]
            p.alignment = PP_ALIGN.LEFT
            run = p.add_run()
            run.text = str(data[r][c])
            run.font.name = FONT
            run.font.size = Pt(header_size if r == 0 else body_size)
            if r == 0:
                run.font.bold = True
                run.font.color.rgb = WHITE
                fill = NAVY
            else:
                run.font.color.rgb = INK if c == 0 else MUTED
                run.font.bold = (c == 0)
                fill = LIGHT if r % 2 == 0 else WHITE
            cell.fill.solid()
            cell.fill.fore_color.rgb = fill
            cell.vertical_anchor = MSO_ANCHOR.MIDDLE
            cell.margin_left = Inches(0.14)
            cell.margin_right = Inches(0.1)
            cell.margin_top = Inches(0.03)
            cell.margin_bottom = Inches(0.03)
    return table


# =========================================================================== #
def build():
    prs = Presentation()
    prs.slide_width = SLIDE_W
    prs.slide_height = SLIDE_H

    # ---- 1. Title -----------------------------------------------------------
    s = blank(prs)
    add_rect(s, Inches(0.72), Inches(1.45), Inches(0.14), Inches(3.3), fill=ACCENT, radius=False)
    add_text(s, "ACTIVITY BASED LEARNING  \u00b7  SOFTWARE ENGINEERING LABORATORY",
             Inches(1.12), Inches(1.05), Inches(11), Inches(0.3), 12, ACCENT, bold=True)
    add_text(s, "Clinic Appointment Booking System", Inches(1.12), Inches(1.45),
             Inches(11.2), Inches(1.5), 42, NAVY, bold=True, line_spacing=1.0)
    add_text(s, "A web-based appointment platform for a multi-speciality clinic",
             Inches(1.12), Inches(2.85), Inches(11), Inches(0.5), 18, MUTED)
    add_rule(s, Inches(1.12), Inches(3.45), Inches(2.2), ACCENT, Pt(3))
    add_text(s, "Bachelor of Technology  \u00b7  Computer Science and Engineering",
             Inches(1.12), Inches(3.62), Inches(11), Inches(0.35), 12, MUTED)

    add_text(s, "SUBMITTED BY", Inches(1.12), Inches(4.2), Inches(6), Inches(0.3), 10,
             MUTED, bold=True)
    col1 = ["Bittu Prasanth Gopal Varma  \u00b7  2025DAMBT10248",
            "Chandu Venkat Rohith  \u00b7  2025DAMBT10303",
            "Burlagadda Sai Prabhu Mithra  \u00b7  2025DAMBT10276"]
    col2 = ["Byragani Dheeraj  \u00b7  2025DAMBT10275",
            "Cheja Nikhileswar  \u00b7  2025DAMBT10311"]
    for i, line in enumerate(col1):
        add_text(s, line, Inches(1.12), Inches(4.5) + Inches(0.34) * i, Inches(6.1),
                 Inches(0.3), 12, INK)
    for i, line in enumerate(col2):
        add_text(s, line, Inches(7.3), Inches(4.5) + Inches(0.34) * i, Inches(5.2),
                 Inches(0.3), 12, INK)

    add_rule(s, Inches(1.12), Inches(5.95), Inches(5.6), LINE, Pt(1))
    add_text(s, "Under the supervision of  Dr. T. Kameswara Rao, Assistant Professor",
             Inches(1.12), Inches(6.05), Inches(9), Inches(0.3), 11.5, MUTED)
    add_text(s, "Vasireddy Venkatadri International Technological University  \u00b7  2026\u201327",
             Inches(1.12), Inches(6.4), Inches(11), Inches(0.3), 11.5, MUTED)

    # ---- 2. Agenda ----------------------------------------------------------
    s = content_slide(prs, "Agenda", "Overview", 2)
    left_items = [("01", "Problem statement"), ("02", "Proposed system"),
                  ("03", "Objectives"), ("04", "System architecture"),
                  ("05", "Modules")]
    right_items = [("06", "Database design"), ("07", "Roles and use cases"),
                   ("08", "Technology stack"), ("09", "Advantages"),
                   ("10", "Future enhancements")]
    add_numbered(s, left_items, M, Inches(1.75), Inches(5.6))
    add_numbered(s, right_items, M + Inches(6.1), Inches(1.75), Inches(5.6))

    # ---- 3. Problem statement ----------------------------------------------
    s = content_slide(prs, "The problem with manual booking", "Problem statement", 3)
    add_bullets(s, [
        "Appointments are taken over the phone and written in a register at the reception desk.",
        "The same time slot is often given to two patients, causing double booking.",
        "Long waiting times and overcrowding at the reception.",
        "Missed appointments; there is no clear view of which doctor is free.",
        "Daily, monthly and doctor-wise reports are prepared by hand.",
    ], M, Inches(1.75), Inches(7.6), Inches(4.4), size=18)
    card = add_rect(s, M + Inches(8.0), Inches(1.85), Inches(3.9), Inches(2.5), fill=ACCENT_SOFT)
    add_text(s, "The result", M + Inches(8.3), Inches(2.1), Inches(3.3), Inches(0.4), 15,
             ACCENT, bold=True)
    add_text(s, "Inefficiency, booking errors and a poor patient experience \u2014 with no reliable data for management.",
             M + Inches(8.3), Inches(2.55), Inches(3.3), Inches(1.6), 14, INK, line_spacing=1.15)

    # ---- 4. Proposed system -------------------------------------------------
    s = content_slide(prs, "A single system for the whole clinic", "Proposed system", 4)
    add_text(s,
             "Clinic Appointment Booking System (CABS) automates the appointment process end to end, "
             "with role-based access for four types of users.",
             M, Inches(1.65), INNER_W, Inches(0.6), 15, MUTED)
    roles = [
        ("Patient", "Search doctors, view free slots, book, cancel or reschedule, and view appointments."),
        ("Receptionist", "Register patients, book on their behalf, check in, collect the fee and mark no-shows."),
        ("Doctor", "View the day's queue and update the consultation status."),
        ("Administrator", "Manage doctors and schedules, set clinic rules and generate reports."),
    ]
    card_w = Inches(2.72)
    gap = Inches(0.39)
    top = Inches(2.5)
    for i, (role, desc) in enumerate(roles):
        left = M + i * (card_w + gap)
        add_rect(s, left, top, card_w, Inches(2.7), fill=WHITE, line=LINE)
        add_rect(s, left, top, card_w, Inches(0.1), fill=ACCENT, radius=False)
        add_text(s, role, left + Inches(0.28), top + Inches(0.4), card_w - Inches(0.5),
                 Inches(0.4), 17, NAVY, bold=True)
        add_text(s, desc, left + Inches(0.28), top + Inches(0.95), card_w - Inches(0.55),
                 Inches(2.0), 12.5, MUTED, line_spacing=1.15)

    # ---- 5. Objectives ------------------------------------------------------
    s = content_slide(prs, "Project objectives", "Objectives", 5)
    add_bullets(s, [
        "Maintain doctor profiles and weekly consultation schedules in one place.",
        "Maintain patient records with a unique Patient ID.",
        "Show the real-time availability of each doctor's time slots.",
        "Allow online and reception booking without double booking.",
        "Allow cancellation and rescheduling within the allowed time.",
    ], M, Inches(1.75), Inches(5.6), Inches(4.6), size=16)
    add_bullets(s, [
        "Reduce no-shows through confirmations and reminders.",
        "Manage check-in and the doctor-wise patient queue.",
        "Generate daily, monthly, doctor-wise and no-show reports.",
        "Provide secure, role-based access for all four user types.",
    ], M + Inches(6.1), Inches(1.75), Inches(5.6), Inches(4.6), size=16)

    # ---- 6. Architecture ----------------------------------------------------
    s = content_slide(prs, "Three-tier client\u2013server architecture", "Architecture", 6)
    layers = [
        ("Presentation layer", "HTML5 \u00b7 CSS3 \u00b7 JavaScript \u00b7 Bootstrap 5",
         "Runs in the browser. Separate responsive views for patients, reception, doctors and the administrator."),
        ("Application layer", "Python 3 \u00b7 Flask",
         "Business logic: authentication, slot generation, booking, check-in, notifications and reports. The slot is re-checked inside a transaction before confirming."),
        ("Data layer", "MySQL 8.0 \u00b7 SQLAlchemy ORM",
         "Stores users, doctors, weekly schedules, patients and appointments, with foreign keys and a unique slot constraint."),
    ]
    top = Inches(1.7)
    for title, tech, desc in layers:
        add_rect(s, M, top, INNER_W, Inches(1.28), fill=WHITE, line=LINE)
        add_rect(s, M, top, Inches(0.14), Inches(1.28), fill=ACCENT, radius=False)
        add_text(s, title, M + Inches(0.38), top + Inches(0.2), Inches(3.1), Inches(0.4), 17,
                 NAVY, bold=True)
        add_text(s, tech, M + Inches(0.38), top + Inches(0.64), Inches(3.1), Inches(0.5), 11.5,
                 ACCENT)
        add_text(s, desc, M + Inches(3.7), top + Inches(0.2), INNER_W - Inches(4.0),
                 Inches(0.95), 12.5, INK, line_spacing=1.12)
        top += Inches(1.52)
    add_text(s, "Separation of concerns keeps the user interface, business logic and data independent and testable.",
             M, Inches(6.35), INNER_W, Inches(0.4), 12, MUTED, italic=True)

    # ---- 7. Modules ---------------------------------------------------------
    s = content_slide(prs, "System modules", "Modules", 7)
    modules = [
        ("01", "Login & Authentication", "Secure, role-based sign-in"),
        ("02", "Patient Management", "Registration and visit history"),
        ("03", "Doctors & Schedules", "Profiles, days and timings"),
        ("04", "Search & Availability", "Free 15-minute slots"),
        ("05", "Appointment Booking", "Token number and slot lock"),
        ("06", "Cancel & Reschedule", "2-hour rule, slot release"),
        ("07", "Check-in & Queue", "Arrival, fee and no-show"),
        ("08", "Notifications", "SMS and e-mail alerts"),
        ("09", "Reports", "Daily, monthly, doctor-wise"),
    ]
    card_w = Inches(3.7)
    card_h = Inches(1.28)
    gap_x = Inches(0.42)
    top0 = Inches(1.72)
    for idx, (num, title, desc) in enumerate(modules):
        row, col = divmod(idx, 3)
        left = M + col * (card_w + gap_x)
        top = top0 + row * Inches(1.52)
        add_rect(s, left, top, card_w, card_h, fill=WHITE, line=LINE)
        add_text(s, num, left + Inches(0.22), top + Inches(0.18), Inches(0.7), Inches(0.4), 18,
                 ACCENT, bold=True)
        add_text(s, title, left + Inches(0.82), top + Inches(0.16), card_w - Inches(1.0),
                 Inches(0.4), 14, NAVY, bold=True)
        add_text(s, desc, left + Inches(0.82), top + Inches(0.58), card_w - Inches(1.0),
                 Inches(0.5), 11, MUTED)

    # ---- 8. Clinic rules ----------------------------------------------------
    s = content_slide(prs, "Clinic rules built into the system", "Business rules", 8)
    data = [
        ["Rule", "Value"],
        ["Slot duration", "15 minutes"],
        ["Booking window", "Up to 30 days in advance"],
        ["Bookings per patient", "One active appointment per doctor per day"],
        ["Cancellation / rescheduling", "Allowed up to 2 hours before the slot"],
        ["No-show", "Patient not checked in 15 minutes after the slot"],
        ["Consultation fee", "Paid at the clinic during check-in"],
        ["Reminder", "SMS / e-mail one day before the appointment"],
    ]
    add_table(s, data, M, Inches(1.8), Inches(8.4),
              [Inches(3.4), Inches(5.0)], row_height=Inches(0.52))
    add_rect(s, M + Inches(8.9), Inches(1.85), Inches(3.0), Inches(3.4), fill=ACCENT_SOFT)
    add_text(s, "Configurable", M + Inches(9.15), Inches(2.1), Inches(2.5), Inches(0.4), 15,
             ACCENT, bold=True)
    add_text(s, "The administrator can change these rules from one place without touching the code.",
             M + Inches(9.15), Inches(2.5), Inches(2.5), Inches(2.4), 13, INK, line_spacing=1.2)

    # ---- 9. Database design -------------------------------------------------
    s = content_slide(prs, "Relational database design", "Data model", 9)
    data = [
        ["Table", "Purpose"],
        ["users", "user_id, username, password hash, role, e-mail"],
        ["doctors", "doctor_id, specialization, fee, room"],
        ["doctor_schedules", "weekly days, start/end time, slot minutes"],
        ["patients", "patient_id, unique mobile, age, address"],
        ["appointments", "patient, doctor, date, slot, token, status"],
    ]
    add_table(s, data, M, Inches(1.8), Inches(8.2),
              [Inches(2.5), Inches(5.7)], row_height=Inches(0.55))
    add_text(s, "Integrity guarantees", M + Inches(8.7), Inches(1.85), Inches(3.2), Inches(0.4),
             15, NAVY, bold=True)
    add_bullets(s, [
        "Primary and foreign keys link every appointment to one patient, one doctor and one slot.",
        "Unique mobile number for each patient.",
        "Unique (doctor, date, slot_time) per active booking.",
        "Status enum tracks the full appointment lifecycle.",
    ], M + Inches(8.7), Inches(2.35), Inches(3.3), Inches(3.6), size=12.5, space=8)

    # ---- 10. Roles & use cases ---------------------------------------------
    s = content_slide(prs, "Actors and their use cases", "Roles & access", 10)
    data = [
        ["Actor", "Use cases"],
        ["Patient", "Login, search doctors, check availability, book, cancel / reschedule, view appointments"],
        ["Receptionist", "Login, register patient, book appointment, check-in patient, mark no-show"],
        ["Doctor", "Login, view appointments, update consultation status"],
        ["Administrator", "Login, manage doctors and schedules, generate reports"],
    ]
    add_table(s, data, M, Inches(1.8), INNER_W,
              [Inches(2.6), Inches(9.29)], row_height=Inches(0.78), body_size=13)
    add_text(s, "Book Appointment includes Check Slot Availability; Mark No-show extends Check-in.",
             M, Inches(6.0), INNER_W, Inches(0.4), 12, MUTED, italic=True)

    # ---- 11. Technology stack ----------------------------------------------
    s = content_slide(prs, "Technology stack", "Implementation", 11)
    data = [
        ["Layer", "Technology"],
        ["Frontend", "HTML5, CSS3, JavaScript, Bootstrap 5"],
        ["Backend", "Python 3 with Flask"],
        ["ORM / Database", "SQLAlchemy, MySQL 8.0"],
        ["Notifications", "SMS gateway API and SMTP e-mail"],
        ["Testing", "PyTest, Selenium, Postman"],
        ["Tools", "VS Code, Git & GitHub, StarUML / draw.io"],
        ["Deployment", "Linux server with Nginx and HTTPS"],
    ]
    add_table(s, data, M, Inches(1.8), Inches(8.4),
              [Inches(2.6), Inches(5.8)], row_height=Inches(0.5), body_size=13)
    add_rect(s, M + Inches(8.9), Inches(1.85), Inches(3.0), Inches(3.1), fill=LIGHT)
    add_text(s, "Open source", M + Inches(9.15), Inches(2.1), Inches(2.5), Inches(0.4), 15,
             NAVY, bold=True)
    add_text(s, "The entire stack is open source and well documented, so there is no licence cost \u2014 only hosting and a small SMS charge.",
             M + Inches(9.15), Inches(2.5), Inches(2.5), Inches(2.2), 12.5, MUTED, line_spacing=1.15)

    # ---- 12. Advantages -----------------------------------------------------
    s = content_slide(prs, "Advantages of the proposed system", "Benefits", 12)
    add_bullets(s, [
        "No double booking of time slots.",
        "Patients can see free slots and book at any time.",
        "Shorter waiting time and less crowding at reception.",
        "Fewer no-shows through confirmations and reminders.",
    ], M, Inches(1.75), Inches(5.6), Inches(4.6), size=17)
    add_bullets(s, [
        "Cancelled slots are released and can be booked again.",
        "Accurate daily and monthly reports in seconds.",
        "Better use of doctors' time and rooms.",
        "Secure, role-based access protects patient data.",
    ], M + Inches(6.1), Inches(1.75), Inches(5.6), Inches(4.6), size=17)

    # ---- 13. Reports & screens ---------------------------------------------
    s = content_slide(prs, "Reports and dashboard screens", "Prototype interface", 13)
    add_bullets(s, [
        "Reception dashboard \u2014 day's queue, waiting and completed counts.",
        "Doctors and schedules \u2014 search, filters, timings and fees.",
        "Add doctor \u2014 weekly schedule with a slot preview.",
        "Patient management \u2014 age, mobile, visits and registration date.",
    ], M, Inches(1.75), Inches(5.7), Inches(4.6), size=15)
    add_bullets(s, [
        "Book appointment \u2014 booked slots struck out, summary with token and fee.",
        "Patient check-in \u2014 find by appointment or mobile, record fee.",
        "No-show and cancellation report \u2014 last 7 days.",
        "Doctor-wise monthly report \u2014 attendance rate and fees.",
    ], M + Inches(6.1), Inches(1.75), Inches(5.7), Inches(4.6), size=15)

    # ---- 14. Future enhancements -------------------------------------------
    s = content_slide(prs, "Future enhancements", "Roadmap", 14)
    add_bullets(s, [
        "Online payment of consultation fees.",
        "Electronic medical records and digital prescriptions.",
        "Video consultation for follow-up visits.",
        "Mobile application with push notifications.",
        "Live queue status display in the waiting area.",
        "Integration with laboratory and pharmacy services.",
    ], M, Inches(1.75), Inches(8.5), Inches(4.6), size=18)

    # ---- 15. Conclusion -----------------------------------------------------
    s = content_slide(prs, "Conclusion", "Summary", 15)
    add_bullets(s, [
        "Applied software engineering practice to analyse and design a Clinic Appointment Booking System.",
        "Captured requirements for patients, receptionists, doctors and the administrator.",
        "Modelled the system with a three-tier architecture, a relational database and UML diagrams.",
        "Prepared a prototype interface for schedules, booking, check-in, no-shows and reports.",
        "Expected outcome: no double booking, shorter waits, fewer no-shows and reliable reports.",
        "Provides a clear basis for the construction and deployment phases.",
    ], M, Inches(1.75), Inches(11.0), Inches(4.8), size=16, space=10)

    # ---- 16. Thank you ------------------------------------------------------
    s = blank(prs)
    add_rect(s, Inches(0.72), Inches(2.2), Inches(0.14), Inches(2.6), fill=ACCENT, radius=False)
    add_text(s, "Thank you", Inches(1.12), Inches(2.2), Inches(10), Inches(1.0), 44, NAVY, bold=True)
    add_text(s, "Questions and discussion", Inches(1.12), Inches(3.35), Inches(10), Inches(0.5),
             18, MUTED)
    add_rule(s, Inches(1.12), Inches(4.05), Inches(2.0), ACCENT, Pt(3))
    add_text(s, "Clinic Appointment Booking System", Inches(1.12), Inches(4.25), Inches(10),
             Inches(0.4), 13, INK)
    add_text(s, "Department of Computer Science and Engineering  \u00b7  2026\u201327",
             Inches(1.12), Inches(4.6), Inches(10), Inches(0.4), 12, MUTED)

    out = os.path.join(
        os.path.dirname(os.path.abspath(__file__)),
        "Clinic_Appointment_Booking_System_Presentation.pptx",
    )
    prs.save(out)
    print("Saved", out, "with", len(prs.slides), "slides")


if __name__ == "__main__":
    build()
