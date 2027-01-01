"""Generate the fictional policy used by both the live example and integration tests."""

from pathlib import Path

import pymupdf as pdf

OUT = Path(__file__).resolve().parents[1] / "sample" / "Travel & Expense Policy.pdf"
doc = pdf.open()


def color(hexcode):
    return (
        pdf.utils.getColor(hexcode)
        if not hexcode.startswith("#")
        else tuple(int(hexcode[i : i + 2], 16) / 255 for i in (1, 3, 5))
    )


def text(x, y, content, size, ink="#1C2140", bold=False):
    page.insert_text(
        (x, y),
        content,
        fontname="hebo" if bold else "helv",
        fontsize=size,
        color=color(ink),
    )


def polygon(points, ink):
    page.draw_polyline(points, color=None, fill=color(ink))


def brand():
    for dx in range(3):
        x = 49 + dx * 12
        polygon([(x, 52), (x + 8, 32), (x + 17, 32), (x + 9, 52)], "#6146DB")
    text(98, 50, "NORTHSTAR", 18, bold=True)


page = doc.new_page(width=612, height=792)
brand()
text(46, 138, "Travel & Expense", 56, bold=True)
text(46, 199, "Policy", 56, bold=True)
text(49, 245, "Employee handbook   /   January 2026", 19, "#626782")
for i in range(100):
    shade = tuple(1 - (i + 1) * k / 100 for k in (0.17, 0.20, 0.005))
    page.draw_rect((0, 265 + 3 * i, 612, 269 + 3 * i), color=None, fill=shade)
page.draw_circle((438, 395), 59, color=None, fill=color("#FFB770"))
for points, ink in [
    (
        [
            (0, 433),
            (88, 399),
            (128, 421),
            (240, 356),
            (316, 421),
            (389, 389),
            (492, 459),
            (612, 395),
        ],
        "#C0B6FA",
    ),
    (
        [
            (0, 373),
            (71, 410),
            (188, 450),
            (267, 414),
            (362, 457),
            (514, 368),
            (612, 412),
        ],
        "#9687ED",
    ),
    (
        [
            (0, 482),
            (157, 407),
            (239, 437),
            (334, 506),
            (460, 445),
            (542, 419),
            (612, 372),
        ],
        "#705ADE",
    ),
    (
        [
            (0, 456),
            (73, 435),
            (128, 477),
            (223, 504),
            (328, 535),
            (431, 505),
            (561, 444),
            (612, 466),
        ],
        "#4B37B4",
    ),
    (
        [
            (0, 486),
            (100, 510),
            (215, 566),
            (359, 583),
            (460, 514),
            (529, 495),
            (612, 443),
        ],
        "#302479",
    ),
]:
    polygon(points + [(612, 631), (0, 631)], ink)
page.draw_bezier(
    (0, 355),
    (195, 221),
    (210, 395),
    (412, 233),
    color=color("#6452C8"),
    width=2.5,
    dashes="[9 8] 0",
)
polygon(
    [
        (417, 227),
        (438, 206),
        (427, 160),
        (435, 155),
        (460, 190),
        (494, 169),
        (505, 169),
        (501, 179),
        (470, 205),
        (490, 245),
        (482, 252),
        (446, 221),
        (423, 234),
        (423, 251),
        (417, 254),
        (409, 232),
        (390, 222),
        (394, 216),
    ],
    "#4231A2",
)
text(50, 710, "Business travel guidelines", 22, bold=True)
text(50, 746, "Illustrative company policy for the VeriQuery demo.", 15, "#626782")
pages = [
    (
        "Planning your trip",
        [
            (
                "1.1  Travel approval",
                "Employees must obtain written approval from their department manager before booking business travel. International trips also require approval from the finance director.",
            ),
            (
                "1.2  Flight bookings",
                "Employees should book domestic flights at least 14 days before departure. Economy class is required for flights under six hours. Premium economy is permitted for longer flights with prior approval.",
            ),
            (
                "1.3  Hotel accommodation",
                "The nightly hotel rate is capped at $180 before taxes. A manager must approve any exception before the reservation is made. Travelers should use the company booking portal.",
            ),
            (
                "1.4  Ground transportation",
                "Use public transportation when practical. Taxis and ride-sharing services are reimbursable when traveling between the airport, hotel and work location.",
            ),
        ],
    ),
    (
        "Daily expenses",
        [
            (
                "2.1  Meal allowance",
                "Employees traveling on company business receive a daily meal allowance of $75 per day. This covers breakfast, lunch and dinner. Alcoholic beverages are excluded from the allowance.",
            ),
            (
                "2.2  Provided meals",
                "When a conference or hotel provides a meal, employees must deduct the cost of that meal from their daily claim. Complimentary meals cannot be claimed separately.",
            ),
            (
                "2.3  Mileage reimbursement",
                "The reimbursement rate for use of a personal vehicle on business trips is $0.67 per mile. This rate includes fuel and vehicle maintenance. Parking and tolls may be claimed separately.",
            ),
            (
                "2.4  Incidental expenses",
                "Travelers may claim reasonable tips and laundry expenses on trips lasting more than five nights. These costs are separate from the daily food allowance.",
            ),
        ],
    ),
    (
        "Expense reporting",
        [
            (
                "3.1  Submission deadline",
                "Employees must submit expense reports within 30 days of returning from a business trip. Reports submitted after the deadline require written justification.",
            ),
            (
                "3.2  Receipt requirements",
                "Itemized receipts are required for individual expenses over $25. Each receipt must show the date, vendor, amount and purpose of the purchase.",
            ),
            (
                "3.3  Reimbursement timeline",
                "Approved expenses are reimbursed within 10 business days of approval. Payments are made by direct deposit to the employee's payroll account.",
            ),
            (
                "3.4  Personal expenses",
                "The company does not reimburse personal entertainment, minibar purchases or costs incurred by family members. Personal charges must be excluded from all expense reports.",
            ),
        ],
    ),
]
for title, sections in pages:
    page = doc.new_page(width=612, height=792)
    brand()
    text(48, 126, title, 36, bold=True)
    for i, (heading, body) in enumerate(sections):
        y = 195 + 144 * i
        text(48, y, heading, 19, "#5742CC", True)
        assert (
            page.insert_textbox(
                (48, y + 16, 560, y + 134),
                body,
                fontsize=14,
                lineheight=1.38,
                color=color("#262B40"),
            )
            >= 0
        )
doc.save(OUT, deflate=True, garbage=4)
