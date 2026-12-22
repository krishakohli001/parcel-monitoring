from lib import *

TOTAL = 14


def p1():
    p = Pg(NAVY)
    for cx, cy, r, c in [(1100, 160, 330, (20, 58, 120)), (140, 1560, 380, (20, 58, 120)), (1180, 1000, 150, (16, 50, 108))]:
        p.ell(cx, cy, r, fill=c)
    p.text(80, 120, "PARCEL\nWATCH", 84, True, WHITE, lh=1.05)
    p.rect(80, 320, 320, 328, fill=MID)
    p.text(80, 365, "Spotting damaged and roughly handled parcels using the CCTV cameras a warehouse already has", 31,
           True, WHITE, maxw=980, lh=1.35)
    p.text(80, 520, "A plain-language overview: what we are doing, how we are doing it, what is finished and what comes next.",
           21, False, SKY, maxw=900)
    # scene panel
    p.rect(80, 680, 1160, 1270, fill=LIGHT, r=24)
    p.rect(80, 1150, 1160, 1270, fill=SKY, r=24)
    p.rect(80, 1150, 1160, 1200, fill=SKY)
    p.line([(80, 1150), (1160, 1150)], MID, 3)
    # view cone
    p.poly([(230, 760), (1130, 780), (1130, 1150), (560, 1150)], fill=(206, 226, 248))
    p.camera(190, 770, 1.7, flip=False)
    p.text(190, 835, "Existing CCTV camera", 15, True, NAVY, "c")
    # shelf of parcels (stack)
    for i in range(3):
        for j in range(3 - i):
            p.parcel(780 + j * 78 + i * 39, 1118 - i * 50, 1.6)
    # worker carrying a parcel
    p.person(470, 1105, 2.4)
    p.parcel(540, 1060, 1.1)
    p.person(1085, 1105, 1.9, col=GREY)
    p.box_label(395, 935, 595, 1148, "person", BLUE)
    p.box_label(745, 1010, 1010, 1148, "parcels", MID, 3)
    p.box_label(525, 1010, 600, 1085, "parcel #7", BLUE, 3, 12)
    p.text(1130, 710, "What the computer sees:", 18, True, NAVY, "r")
    p.text(1130, 738, "boxes drawn around people and parcels", 16, False, INK, "r")
    # fact tiles
    for i, (big, small) in enumerate([("15", "cameras already installed at the site"),
                                       ("3", "problems the system watches for"),
                                       ("7 of 25", "build steps finished so far")]):
        x0 = 80 + i * 365
        p.rect(x0, 1350, x0 + 345, 1560, fill=(24, 68, 138), outline=MID, w=2, r=18)
        p.text(x0 + 172, 1380, big, 52, True, WHITE, "c")
        p.text(x0 + 172, 1470, small, 17, False, SKY, "c", maxw=290)
    p.text(80, 1650, "Status as recorded in the project files on 22 December 2026.", 16, False, SKY)
    p.text(80, 1678, "Results quoted in this document come from sample footage and simulations, not yet from the real site.",
           16, False, SKY)
    return p


def p2():
    p = Pg()
    p.header(2, "Why this project exists", "The problem, the place, and what we hope to change", TOTAL)
    y = p.text(70, 170, "A warehouse sends parcels on long road journeys. A parcel that is damaged before it leaves is usually "
               "discovered only when the customer opens it, days later. By then the repair, the refund and the complaint "
               "have all become more expensive. If the damage is noticed before loading, the parcel can be held, "
               "repacked or reported to the sender.", 19, maxw=1100, lh=1.45)
    p.text(70, y + 10, "The cameras that are already on the ceiling can help us notice problems early.", 19, True, NAVY, maxw=1100)

    # journey strip
    p.text(70, 400, "A parcel's journey through the warehouse", 24, True, NAVY)
    stations = [("Parcels\narrive", "truck"), ("Sorted\nby hand", "person"), ("Stacked on\nthe floor", "parcel"),
                ("Barcode\nscanned", "barcode"), ("Loaded onto\na truck", "truck"), ("Long road\njourney", "truck")]
    x0, step = 148, 188
    for i, (lab, ic) in enumerate(stations):
        cx = x0 + i * step
        p.rect(cx - 78, 450, cx + 78, 640, fill=PALE, outline=SKY, w=2, r=16)
        cy = 520
        getattr(p, ic)(cx, cy, 1.15)
        p.text(cx, 570, lab, 16, True, NAVY, "c", lh=1.25)
        if i < 5:
            p.arrow([(cx + 82, 545), (cx + step - 82, 545)], MID, 3, 12)
    # risk markers
    for n, cx in [(1, x0 + 1 * step), (2, x0 + 2 * step), (3, x0 + 3 * step)]:
        p.num(cx + 62, 458, n, 17, size=17)
    p.rect(70, 680, 1170, 905, fill=WHITE, outline=SKY, w=2, r=16)
    risks = [("Rough handling", "Parcels are thrown or dropped while being sorted and moved."),
             ("Unsafe stacking", "Stacks lean, overhang, are too high, or put heavy parcels on light ones."),
             ("Damage at the scan point", "Every parcel is scanned before loading. This is the last good chance to look at it closely.")]
    for i, (t, b) in enumerate(risks):
        yy = 700 + i * 70
        p.num(105, yy + 24, i + 1, 17, size=17)
        p.text(140, yy + 2, t, 18, True, NAVY)
        p.text(140, yy + 26, b, 15, False, INK, maxw=990)

    # the site
    p.text(70, 945, "The site we are working with", 24, True, NAVY)
    facts = [("About 100 x 100 ft", "floor area"), ("15 cameras", "CP Plus, 4 megapixel"), ("1 recorder", "all cameras record to one NVR"),
             ("By hand", "parcels are moved by people")]
    for i, (a, b) in enumerate(facts):
        x = 70 + i * 275
        p.rect(x, 995, x + 255, 1110, fill=PALE, outline=SKY, r=14)
        p.text(x + 127, 1015, a, 19, True, BLUE, "c")
        p.text(x + 127, 1052, b, 14, False, INK, "c", maxw=225, lh=1.25)
    p.text(70, 1130, "We do not yet have any recordings from the site, and we do not yet know the cameras' frame rate. "
           "Both are needed before the system can be tested for real. Until then we build on public sample footage.",
           16, False, GREY, maxw=1100)

    # before / after
    p.text(70, 1245, "What we want to change", 24, True, NAVY)
    rows = [("Today", ["Damaged\nparcel", "Loaded onto\ntruck", "Delivered", "Customer\ncomplains"], False),
            ("With the system", ["Damaged\nparcel", "Alert to a\nreviewer", "Parcel held\nand checked", "Repacked or\nsender told"], True)]
    for r, (lab, steps, good) in enumerate(rows):
        y0 = 1300 + r * 170
        p.rect(70, y0, 1170, y0 + 140, fill=PALE if not good else LIGHT, outline=SKY, r=14)
        p.text(95, y0 + 52, lab, 18, True, NAVY)
        for i, s in enumerate(steps):
            cx = 360 + i * 215
            p.rect(cx - 90, y0 + 30, cx + 90, y0 + 110, fill=NAVY if good and i > 0 else WHITE, outline=BLUE if good else GREY, w=2, r=12)
            p.text(cx, y0 + 46, s, 16, True, WHITE if good and i > 0 else INK, "c", lh=1.25)
            if i < 3:
                p.arrow([(cx + 94, y0 + 70), (cx + 121, y0 + 70)], MID, 3, 11)
    p.text(70, 1642, "The system raises an alert. A person looks at it and decides. It never decides blame on its own.", 16, True, NAVY)
    return p


def p3():
    p = Pg()
    p.header(3, "The three things the system watches for", "Each one is explained with a simple picture", TOTAL)
    cards = [
        ("1  Rough handling", "Throws and drops",
         "It looks for a parcel that leaves a person's hands, falls quickly and stops suddenly. "
         "A throw also travels sideways; a drop falls straight down.\n\nTarget when tested on staged clips: at least 8 in 10 caught, "
         "with no more than 1 in 10 normal clips wrongly flagged."),
        ("2  Hazardous stacking", "Stacks that may fall or block the way",
         "A picture is taken every 30 to 60 seconds when nobody blocks the view. The computer checks each stack for leaning, "
         "overhang, height, a large parcel on a small one, and a blocked aisle.\n\nTarget on staged stacks: at least 8 in 10 bad stacks flagged."),
        ("3  Damage at the scan point", "Harm to the parcel itself",
         "A camera close to the scan point looks for tears, punctures, crushed corners, open flaps and wet stains. "
         "A wide ceiling camera cannot see small damage, so a closer view is needed.\n\nTarget on staged boxes: at least 8 in 10 damaged boxes caught, "
         "no more than 1 in 10 intact boxes flagged."),
    ]
    needs = [["15 frames a second or more", "A clear view of the parcel"],
             ["A view with no one in front", "A snapshot each minute"],
             ["Camera about 1.5 m away", "Good lighting"]]
    for i, (t, sub, body) in enumerate(cards):
        y0 = 165 + i * 505
        p.rect(70, y0, 1170, y0 + 480, fill=PALE, outline=SKY, r=18)
        p.rect(70, y0, 1170, y0 + 66, fill=NAVY, r=18)
        p.rect(70, y0 + 40, 1170, y0 + 66, fill=NAVY)
        p.text(98, y0 + 17, t, 24, True, WHITE)
        p.text(1145, y0 + 22, sub, 16, False, SKY, "r")
        yy = p.text(560, y0 + 92, body, 18, False, INK, maxw=575, lh=1.5)
        p.text(560, y0 + 340, "Needs", 15, True, BLUE)
        x = 560
        for chip in needs[i]:
            x = p.pill(x, y0 + 366, chip, LIGHT, NAVY, 14, 14, 30) + 8
        # illustration panel
        ix0, iy0, ix1, iy1 = 95, y0 + 90, 530, y0 + 450
        p.rect(ix0, iy0, ix1, iy1, fill=WHITE, outline=SKY, r=12)
        if i == 0:
            gy = iy1 - 60
            p.line([(ix0 + 20, gy), (ix1 - 20, gy)], GREY, 3)
            p.person(150, gy - 40, 1.6)
            p.parcel(215, gy - 110, 0.8)
            pts = []
            x_a, y_a, x_b, y_b = 240, gy - 125, 465, gy - 30
            for k in range(0, 41):
                tt = k / 40
                pts.append((x_a + (x_b - x_a) * tt, y_a - 95 * (1 - (2 * tt - 1) ** 2) + (y_b - y_a) * tt ** 1.6))
            p.line(pts, BLUE, 4, dash=(10, 8))
            p.parcel(470, gy - 22, 0.8)
            p.text(ix0 + 30, iy0 + 16, "THROW: leaves the hands, travels\nsideways, lands hard", 14, True, NAVY, lh=1.3)
            p.text(ix0 + 30, iy1 - 38, "A drop looks similar, but falls straight down.", 12, False, GREY)
        elif i == 1:
            gy = iy1 - 40
            p.line([(ix0 + 20, gy), (ix1 - 20, gy)], GREY, 3)
            for r_, n_ in enumerate([3, 2, 1]):
                for c_ in range(n_):
                    p.parcel(135 + c_ * 66 + r_ * 33, gy - 26 - r_ * 46, 1.0)
            p.tick(205, iy0 + 40, 17)
            p.text(205, iy0 + 66, "Neat", 14, True, NAVY, "c")
            p.parcel(350, gy - 26, 1.0)
            p.parcel(405, gy - 26, 1.0)
            p.parcel(378, gy - 72, 1.0)
            p.parcel(408, gy - 118, 1.0)
            p.parcel(446, gy - 164, 1.0)
            p.line([(330, gy - 215), (330, gy - 20)], GREY, 2, dash=(6, 5))
            p.cross(400, iy0 + 40, 17)
            p.text(400, iy0 + 66, "Leaning, overhanging, too high", 14, True, NAVY, "c", maxw=180)
        else:
            p.rect(ix0 + 25, iy1 - 70, ix1 - 25, iy1 - 40, fill=LIGHT, r=6)
            p.parcel(215, iy1 - 120, 2.2)
            p.line([(190, iy1 - 160), (215, iy1 - 140), (205, iy1 - 120), (230, iy1 - 100)], NAVY, 4)
            p.camera(400, iy0 + 70, 1.3, flip=True)
            p.poly([(375, iy0 + 85), (300, iy1 - 170), (300, iy1 - 90)], fill=(206, 226, 248))
            p.parcel(215, iy1 - 120, 2.2)
            p.line([(190, iy1 - 160), (215, iy1 - 140), (205, iy1 - 120), (230, iy1 - 100)], NAVY, 4)
            p.ell(300, iy1 - 160, 34, outline=BLUE, w=4)
            p.line([(324, iy1 - 136), (352, iy1 - 108)], BLUE, 6)
            p.text(ix0 + 30, iy0 + 16, "Close camera at the scan point", 14, True, NAVY)
    return p


def p4():
    p = Pg()
    p.header(4, "How the system works, step by step", "From a camera picture to a decision made by a person", TOTAL)
    steps = [
        ("A camera records video", "The cameras already record to the warehouse recorder (NVR). The system reads that video; it does not need new cameras for most jobs.", "cam"),
        ("The computer reads it frame by frame", "A video is a fast series of still pictures, called frames. The computer looks at them one after another and keeps the time of each.", "frames"),
        ("It finds people and parcels", "A program called a detector draws a box around every person and every parcel it can see, with a score for how sure it is.", "detect"),
        ("It follows each one", "A tracker gives every person and parcel a number and follows it from frame to frame, so a parcel can be followed as it moves.", "track"),
        ("Checks look for problems", "Separate checks study the movement and the pictures: was a parcel thrown, is a stack unsafe, is a box damaged. A finding is saved as an event with a short reason.", "rules"),
        ("A person reviews the alert", "A reviewer watches a short clip, then confirms or rejects the alert and writes a reason. Confirmed and rejected events later help to improve the system.", "review"),
    ]
    for i, (t, b, ic) in enumerate(steps):
        y0 = 165 + i * 252
        p.rect(70, y0, 1170, y0 + 222, fill=PALE, outline=SKY, r=16)
        p.num(112, y0 + 111, i + 1, 26, size=26)
        # picture
        ix0, iy0 = 165, y0 + 22
        p.rect(ix0, iy0, ix0 + 330, iy0 + 178, fill=WHITE, outline=SKY, r=10)
        cx, cy = ix0 + 165, iy0 + 89
        if ic == "cam":
            p.camera(cx - 80, cy - 20, 1.5)
            p.poly([(cx - 20, cy - 20), (cx + 140, cy - 70), (cx + 140, cy + 60)], fill=(206, 226, 248))
            p.parcel(cx + 60, cy + 30, 1.0)
        elif ic == "frames":
            for k in range(3):
                x = cx - 125 + k * 90
                p.rect(x, cy - 50 + k * 8, x + 80, cy + 20 + k * 8, fill=LIGHT, outline=BLUE, w=2, r=4)
                p.parcel(x + 38 + k * 10, cy - 10 + k * 8, 0.55)
            p.text(cx, cy + 62, "frame 1   frame 2   frame 3", 12, False, GREY, "c")
        elif ic == "detect":
            p.person(cx - 80, cy + 18, 1.2)
            p.parcel(cx + 60, cy + 30, 1.1)
            p.box_label(cx - 112, cy - 42, cx - 48, cy + 62, "person 0.9", BLUE, 3, 11)
            p.box_label(cx + 18, cy - 12, cx + 110, cy + 60, "parcel 0.7", MID, 3, 11)
        elif ic == "track":
            p.line([(cx - 120, cy + 40), (cx - 60, cy + 10), (cx, cy - 10), (cx + 60, cy - 18)], MID, 3, dash=(8, 6))
            p.person(cx + 90, cy + 20, 1.1)
            p.box_label(cx + 55, cy - 36, cx + 126, cy + 60, "ID 12", BLUE, 3, 11)
            p.text(cx - 120, cy + 56, "path followed over time", 12, False, GREY)
        elif ic == "rules":
            for k, (t_, ok) in enumerate([("Fast fall, sudden stop?", True), ("Stack leaning?", False), ("Tear or dent?", False)]):
                yy = cy - 56 + k * 40
                p.rect(cx - 140, yy, cx + 140, yy + 32, fill=LIGHT, r=8)
                p.text(cx - 128, yy + 7, t_, 14, True, NAVY)
                p.bell(cx + 112, yy + 18, 0.45) if ok else p.line([(cx + 100, yy + 16), (cx + 124, yy + 16)], GREY, 3)
        else:
            p.monitor(cx - 20, cy - 8, 1.5)
            p.tick(cx + 92, cy + 36, 15)
            p.cross(cx + 128, cy + 36, 15, MID)
        p.text(525, y0 + 28, t, 22, True, NAVY, maxw=620)
        p.text(525, y0 + 68, b, 17, False, INK, maxw=620, lh=1.45)
        if i < 5:
            p.arrow([(112, y0 + 222 + 2), (112, y0 + 252 - 2)], BLUE, 3, 11)
    p.text(70, 1672 - 6, "", 12)
    return p


def p5():
    p = Pg()
    p.header(5, "Architecture: how the parts fit together", "Each box is a separate program that can be built and tested on its own", TOTAL)
    BUILT, PLAN = "built", "plan"
    XS = [(100, 390), (445, 735), (790, 1080)]

    def blk(col, y0, y1, title, sub, state, x=None):
        x0, x1 = x if x else XS[col]
        built = state == BUILT
        if built:
            p.rect(x0, y0, x1, y1, fill=NAVY, r=12)
        else:
            p.rect(x0, y0, x1, y1, fill=WHITE, r=12)
            p.drect(x0, y0, x1, y1, BLUE, 2)
        yy = p.text((x0 + x1) / 2, y0 + 14, title, 16, True, WHITE if built else NAVY, "c", maxw=x1 - x0 - 24, lh=1.25)
        p.text((x0 + x1) / 2, yy + 6, sub, 13, False, SKY if built else GREY, "c", maxw=x1 - x0 - 28, lh=1.3)

    def layer(y0, y1, label):
        p.rect(70, y0, 1110, y1, fill=PALE, outline=SKY, r=14)
        p.text(88, y0 + 8, label, 15, True, BLUE)

    layer(160, 330, "1  VIDEO IN")
    blk(0, 205, 310, "Recorded video files", "Used today: 11 public clips", BUILT)
    blk(1, 205, 310, "Live cameras via the NVR", "Planned. Same interface as files", PLAN)
    blk(2, 205, 310, "Checkpoint camera", "Planned. Close view at the scan point, if needed", PLAN)
    p.arrow([(590, 332), (590, 372)], BLUE, 4)
    layer(372, 570, "2  FINDING AND FOLLOWING")
    blk(0, 420, 540, "Detector", "Finds people and parcels in each frame", BUILT)
    blk(1, 420, 540, "Tracker", "Gives each one a number and follows it", BUILT)
    blk(2, 420, 540, "Fast parcel detector", "Planned. Needed to follow thrown parcels", PLAN)
    p.arrow([(392, 480), (443, 480)], BLUE, 4)
    p.arrow([(788, 480), (737, 480)], BLUE, 3, dash=(8, 6))
    p.arrow([(590, 572), (590, 612)], BLUE, 4)
    layer(612, 832, "3  THREE INDEPENDENT CHECKERS")
    blk(0, 660, 810, "Handling checker", "Throw and drop rules. Tested on simulated paths; not yet connected", BUILT)
    blk(1, 660, 810, "Stacking checker", "Planned. Lean, overhang, height, blocked aisle", PLAN)
    blk(2, 660, 810, "Damage checker", "Planned. Tears, punctures, crushed corners, wet stains", PLAN)
    p.arrow([(590, 834), (590, 874)], BLUE, 4)
    layer(874, 1100, "4  RECORDS AND EVIDENCE")
    blk(0, 920, 1070, "Event store", "A list of every alert with its type, time, score and a one-sentence reason", BUILT)
    blk(1, 920, 1070, "Evidence clips", "A short video around each alert, with head areas pixelated", BUILT)
    blk(2, 920, 1070, "Parcel identity", "Planned. Match an alert to a barcode scan by time and station", PLAN)
    p.arrow([(590, 1102), (590, 1142)], BLUE, 4)
    layer(1142, 1360, "5  PEOPLE")
    blk(0, 1190, 1340, "Dashboard", "Camera wall, alert list and clip player. Runs on one computer, no login yet", BUILT, x=(100, 480))
    p.arrow([(482, 1265), (558, 1265)], BLUE, 4)
    p.rect(560, 1190, 1080, 1340, fill=LIGHT, outline=BLUE, r=12, w=2)
    p.person(630, 1292, 1.2)
    p.text(700, 1208, "Reviewer", 17, True, NAVY)
    p.text(700, 1236, "Watches the clip, then confirms or rejects the alert and writes a reason. "
           "Reviewed alerts become training examples (dashed arrow).", 13, False, INK, maxw=360, lh=1.35)
    p.arrow([(1082, 1265), (1140, 1265), (1140, 470), (1082, 470)], MID, 3, dash=(10, 7), head=14)
    p.rect(100, 1385, 1080, 1465, fill=WHITE, r=12)
    p.drect(100, 1385, 1080, 1465, MID, 2, (4, 6))
    p.text(120, 1397, "Optional second opinion (a vision-language model)", 15, True, NAVY)
    p.text(120, 1420, "Looks only at pictures an alert has already flagged, never at continuous video. Whether it runs on a "
           "cloud service, on the site's own computer, or not at all is an open decision.", 13, False, INK, maxw=940, lh=1.3)
    p.rect(100, 1500, 128, 1524, fill=NAVY, r=5)
    p.text(138, 1503, "Built and tested", 15, False, INK)
    p.rect(330, 1500, 358, 1524, fill=WHITE, r=5)
    p.drect(330, 1500, 358, 1524, BLUE, 2, (4, 3))
    p.text(368, 1503, "Planned", 15, False, INK)
    p.line([(480, 1512), (520, 1512)], MID, 3, dash=(8, 5))
    p.text(530, 1503, "Feedback or optional link", 15, False, INK)
    p.text(70, 1560, "How the parts talk to each other", 19, True, NAVY)
    p.text(70, 1592, "The parts exchange only a few agreed record types: a Detection (one box in one frame), a TrackPoint "
           "(a Detection with a tracking number) and an Event (an alert). Because the formats are fixed, different "
           "people can build different boxes at the same time without breaking each other's work.", 15, False, INK, maxw=1100, lh=1.42)
    return p


def p6():
    p = Pg()
    p.header(6, "Network diagram: how video and data travel", "A proposed layout for the site. Items marked new have not been installed or confirmed", TOTAL)
    p.rect(60, 160, 1180, 1420, fill=WHITE, r=20)
    p.drect(60, 160, 1180, 1420, NAVY, 3, (14, 8))
    p.text(80, 168, "SITE NETWORK: nothing leaves this boundary", 14, True, NAVY)

    def zlabel(y, t, right=False):
        if right:
            p.text(1130, y, t, 16, True, BLUE, "r")
        else:
            p.text(110, y, t, 16, True, BLUE)

    p.rect(90, 200, 1150, 480, fill=PALE, outline=SKY, r=16)
    zlabel(212, "Warehouse floor, about 100 x 100 ft  (existing)")
    for r_ in range(3):
        for c_ in range(5):
            p.camera(155 + c_ * 80, 290 + r_ * 62, 0.55)
    p.text(105, 450, "15 CP Plus 4 MP cameras", 14, True, NAVY)
    p.rect(560, 245, 830, 400, fill=WHITE, r=12)
    p.drect(560, 245, 830, 400, BLUE, 2)
    p.camera(615, 312, 0.9)
    p.text(670, 282, "Checkpoint\ncamera (new,\nif needed)", 14, True, NAVY, lh=1.25)
    p.text(670, 350, "at the scan point", 12, False, GREY)
    p.rect(860, 245, 1130, 400, fill=WHITE, outline=SKY, r=12)
    p.barcode(920, 322, 0.95)
    p.text(975, 296, "Barcode scan\nsystem (existing)", 14, True, NAVY, lh=1.25)
    p.text(975, 346, "time, station,\nparcel ID", 12, False, GREY, lh=1.25)

    p.rect(90, 560, 1150, 790, fill=PALE, outline=SKY, r=16)
    zlabel(572, "Network room  (existing)", True)
    p.switch(230, 690, 1.4)
    p.text(230, 732, "Network switch", 14, True, NAVY, "c")
    p.text(230, 752, "layout not yet known", 12, False, GREY, "c")
    p.nvr(560, 690, 1.5)
    p.text(560, 732, "NVR (video recorder)", 14, True, NAVY, "c")
    p.text(560, 752, "keeps the recordings", 12, False, GREY, "c")
    p.arrow([(300, 690), (480, 690)], MID, 4, 14)
    p.rect(800, 610, 1100, 770, fill=WHITE, outline=SKY, r=12)
    p.text(820, 622, "Still to confirm", 14, True, NAVY)
    p.text(820, 648, "Frame rate and bitrate of each camera, and the NVR's stream address. A common address form exists but is unverified for this model.", 12, False, INK, maxw=265, lh=1.3)
    p.arrow([(230, 482), (230, 650)], MID, 4, 14)
    p.text(246, 500, "network cables (power over the cable is assumed)", 12, False, GREY)
    p.arrow([(630, 402), (630, 540), (290, 540), (290, 652)], BLUE, 3, 12, dash=(9, 6))

    p.rect(90, 870, 1150, 1100, fill=PALE, outline=SKY, r=16)
    zlabel(880, "Analysis server  (new)")
    p.server(230, 990, 1.2)
    p.text(230, 1052, "Computer with a graphics card", 13, True, NAVY, "c")
    p.text(420, 930, "Runs the programs from the architecture\npage: detector, tracker, checkers and\nevent store.", 14, False, INK, lh=1.35)
    p.text(420, 1020, "Server size: to be chosen after a load\ntest of all 15 streams.", 14, False, INK, lh=1.35)
    p.arrow([(560, 775), (560, 868)], BLUE, 4, 14)
    p.text(574, 806, "live video (RTSP)", 13, True, BLUE)
    p.text(574, 824, "main-quality stream", 12, False, GREY)
    p.arrow([(930, 402), (930, 520), (1142, 520), (1142, 990), (1102, 990)], BLUE, 3, 12, dash=(9, 6))
    p.text(944, 420, "scan records", 12, True, BLUE)
    p.rect(800, 910, 1100, 1070, fill=WHITE, outline=SKY, r=12)
    p.text(820, 924, "Event store", 14, True, NAVY)
    p.text(820, 950, "Alerts, clips and review notes are saved here. Alerts can later be matched to a scan record.", 12, False, INK, maxw=265, lh=1.3)

    p.rect(90, 1180, 1150, 1400, fill=PALE, outline=SKY, r=16)
    zlabel(1192, "Review desk  (new)", True)
    p.monitor(230, 1290, 1.4)
    p.text(230, 1352, "Reviewer's computer", 14, True, NAVY, "c")
    p.arrow([(230, 1102), (230, 1240)], BLUE, 4, 14)
    p.text(246, 1130, "dashboard as a web page,", 13, True, BLUE)
    p.text(246, 1148, "local network only", 13, False, GREY)
    p.text(430, 1230, "Today the dashboard runs on one computer only and has no login. "
           "A login must be added before other computers on the network use it.", 14, False, INK, maxw=690, lh=1.4)
    p.lock(450, 1345, 0.7)
    p.text(490, 1318, "No video or pictures leave the site until the owner decides about cloud services (decision D-07).", 13, True, NAVY, maxw=600, lh=1.3)

    p.cloud(1030, 1475, 1.3)
    p.line([(990, 1445), (1075, 1505)], BLUE, 6)
    p.line([(1075, 1445), (990, 1505)], BLUE, 6)
    p.text(1030, 1522, "Internet: not used for video", 14, True, NAVY, "c")
    p.text(70, 1445, "Key", 16, True, NAVY)
    p.line([(70, 1490), (130, 1490)], MID, 4)
    p.text(142, 1480, "Video", 14, False, INK)
    p.line([(70, 1520), (130, 1520)], BLUE, 3, dash=(9, 6))
    p.text(142, 1510, "Data or planned link", 14, False, INK)
    p.rect(70, 1545, 98, 1565, fill=PALE, outline=SKY, r=4)
    p.text(108, 1543, "Shaded zone: a group of equipment", 14, False, INK)
    p.text(70, 1610, "This layout is a proposal. The real switches, cabling and NVR settings have not been checked.", 13, True, NAVY, maxw=1100)
    return p
