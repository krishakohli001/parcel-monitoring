import os
from lib import *
from PIL import Image

TOTAL = 14


def p7():
    p = Pg()
    p.header(7, "A closer look at each check", "How a throw is recognised, how a stack is judged, and how damage is checked", TOTAL)
    p.text(70, 160, "A. How a throw is recognised", 24, True, NAVY)
    panels = [("1  Held", "The parcel moves together with a person."),
              ("2  Released", "It leaves the hands and moves sideways or upward."),
              ("3  Falls fast", "It falls quickly along a curved path."),
              ("4  Stops suddenly", "It lands and then stays still for a moment.")]
    for i, (t, b) in enumerate(panels):
        x0 = 70 + i * 280
        p.rect(x0, 205, x0 + 255, 420, fill=WHITE, outline=SKY, r=12)
        gy = 385
        p.line([(x0 + 14, gy), (x0 + 241, gy)], GREY, 3)
        if i == 0:
            p.person(x0 + 90, gy - 40, 1.5)
            p.parcel(x0 + 150, gy - 70, 0.9)
        elif i == 1:
            p.person(x0 + 60, gy - 40, 1.5)
            p.parcel(x0 + 150, gy - 100, 0.9)
            p.arrow([(x0 + 188, gy - 108), (x0 + 240, gy - 132)], BLUE, 4, 12)
        elif i == 2:
            pts = [(x0 + 70 + k * 5, gy - 135 + 120 * (k / 24) ** 2) for k in range(25)]
            p.line(pts, BLUE, 4, dash=(9, 7))
            p.parcel(x0 + 155, gy - 80, 0.8)
            p.arrow([(x0 + 225, gy - 150), (x0 + 225, gy - 85)], MID, 5, 14)
            p.text(x0 + 225, gy - 72, "fast", 12, True, MID, "c")
        else:
            p.parcel(x0 + 130, gy - 22, 0.9)
            p.line([(x0 + 70, gy - 12), (x0 + 90, gy - 12)], MID, 3)
            p.line([(x0 + 175, gy - 12), (x0 + 195, gy - 12)], MID, 3)
            p.text(x0 + 127, gy - 90, "still", 14, True, NAVY, "c")
        p.text(x0 + 14, 220, t, 16, True, NAVY)
        p.text(x0, 432, b, 14, False, INK, maxw=250, lh=1.35)
    p.card(70, 520, 1170, 700, None, None, fill=PALE)
    p.text(95, 538, "Throw or drop?", 18, True, NAVY)
    p.text(95, 568, "Both involve a fast fall and a sudden stop. If the parcel travelled well sideways beyond the person's own movement, "
           "or rose first, it is called a throw. Otherwise it is called a drop. Distances are measured in parcel sizes, "
           "because the cameras are not calibrated to real metres.", 15, False, INK, maxw=1040, lh=1.45)
    p.text(95, 650, "Frame rate matters: at 5 pictures a second the rules miss too many falls; at 15 or more they work well.", 15, True, BLUE, maxw=1040)

    p.text(70, 740, "B. How a stack is judged", 24, True, NAVY)
    items = ["Lean", "Overhang", "Height", "Large on small", "Blocked aisle"]
    for i, t in enumerate(items):
        x0 = 70 + i * 222
        p.rect(x0, 790, x0 + 202, 990, fill=WHITE, outline=SKY, r=12)
        gy = 945
        p.line([(x0 + 12, gy), (x0 + 190, gy)], GREY, 3)
        cx = x0 + 101
        if i == 0:
            p.poly([(cx - 30, gy), (cx + 5, gy), (cx + 50, gy - 85), (cx + 15, gy - 85)], fill=MID, outline=NAVY)
            p.line([(cx - 30, gy), (cx - 30, gy - 100)], GREY, 2, dash=(5, 4))
        elif i == 1:
            p.parcel(cx - 30, gy - 24, 1.0)
            p.parcel(cx + 22, gy - 70, 1.0)
            p.line([(cx - 8, gy - 120), (cx - 8, gy)], GREY, 2, dash=(5, 4))
        elif i == 2:
            for r_ in range(3):
                p.parcel(cx - 20, gy - 20 - r_ * 32, 0.8)
            p.arrow([(cx + 58, gy), (cx + 58, gy - 120)], BLUE, 3, 10)
        elif i == 3:
            p.parcel(cx, gy - 20, 0.8)
            p.rect(cx - 56, gy - 82, cx + 56, gy - 42, fill=MID, outline=NAVY, w=2)
        else:
            p.parcel(cx - 60, gy - 24, 0.9)
            p.parcel(cx + 60, gy - 24, 0.9)
            p.parcel(cx, gy - 24, 0.7)
            p.text(cx, gy + 22, "walking path", 12, True, NAVY, "c")
            p.arrow([(cx - 80, gy + 12), (cx + 80, gy + 12)], BLUE, 3, 10, dash=(8, 5))
        p.text(cx, 800, t, 16, True, NAVY, "c")
    p.text(70, 1005, "Each stack receives a score for each hazard. A stack that scores above the limit is shown to a reviewer with the picture and a one-line reason.", 15, False, INK, maxw=1100, lh=1.4)

    p.text(70, 1070, "C. How damage is checked at the scan point", 24, True, NAVY)
    flow = [("Parcel stops at\nthe scan point", "parcel"), ("Close camera records\nseveral frames", "camera"),
            ("Best 3 to 5 frames\nare picked", "monitor"), ("Each frame is\nscored", "server"), ("Scores are\ncombined", "bell")]
    for i, (t, ic) in enumerate(flow):
        x0 = 70 + i * 222
        p.rect(x0, 1120, x0 + 195, 1290, fill=PALE, outline=SKY, r=12)
        c = x0 + 97
        if ic == "parcel":
            p.parcel(c, 1175, 1.0)
        elif ic == "camera":
            p.camera(c, 1170, 1.0)
        elif ic == "monitor":
            p.monitor(c, 1172, 0.8)
        elif ic == "server":
            p.server(c, 1175, 0.7)
        else:
            p.bell(c, 1180, 0.9)
        p.text(c, 1226, t, 14, True, NAVY, "c", lh=1.3)
        if i < 4:
            p.arrow([(x0 + 198, 1205), (x0 + 220, 1205)], BLUE, 3, 10)
    p.text(70, 1315, "Damage types", 17, True, NAVY)
    x = 70
    for t in ["Tear", "Puncture", "Crushed corner", "Open flap", "Wet or stained"]:
        x = p.pill(x, 1345, t, NAVY, WHITE, 15, 16, 34) + 10
    p.card(70, 1415, 1170, 1585, None, None, fill=LIGHT, outline=SKY)
    p.text(95, 1432, "Why a close camera is needed", 18, True, NAVY)
    p.text(95, 1464, "A defect must be about 10 pixels wide in the picture before the computer can reliably see it. "
           "A puncture 1 cm across therefore needs about 1,000 pixels for every metre of the scene. "
           "A ceiling camera watching a wide floor cannot give that, which is why a close camera at the scan point is proposed. "
           "The staged tests will measure how well damage is seen from 1.5 m and from 6 to 8 m, and that decides where the camera goes.",
           15, False, INK, maxw=1040, lh=1.45)
    return p


def p8():
    p = Pg()
    p.header(9, "Deployment strategy: a careful, step-by-step rollout", "Each step must pass its gate before the next begins", TOTAL)
    steps = [
        ("Build on recorded video", "NOW", "The software is built and tested on 11 public warehouse clips, because there is no site footage yet.",
         "Gate: tests pass and all 11 clips are processed."),
        ("Test on staged clips", "NEXT", "We film throws, drops, stacks and damaged boxes ourselves, in at least two sessions on different days. One session is never used for tuning.",
         "Gate: results logged by type; target of 8 in 10 met."),
        ("Audit the cameras and connect the NVR", "PLANNED", "Check each of the 15 cameras for frame rate, sharpness, lighting and blind spots. Workers are told and local rules are checked first. Then all streams run for 24 hours.",
         "Gate: every camera has a verdict; 24-hour run logged."),
        ("Load test and choose the server", "PLANNED", "Measure the computing power that 15 live streams need, then recommend a server.",
         "Gate: server size recommended from measurements."),
        ("Shadow mode, about 4 weeks", "PLANNED", "The system runs on live video but only a reviewer sees the alerts. Nothing reaches the floor. Settings are tuned on site data.",
         "Gate: targets met on days not used for tuning."),
        ("Pilot on one dock, about 4 weeks", "PLANNED", "Alerts reach the dock team, who hold and inspect parcels.",
         "Gate: fewer damaged parcels leave than before, and staff still act on alerts."),
        ("Scale to all docks", "PLANNED", "Every dock goes live. The system is retrained from reviewed alerts, and its accuracy and camera health are monitored.",
         "Gate: all docks live; targets held for a month."),
    ]
    y = 165
    railx = 112
    p.line([(railx, y + 30), (railx, y + 6 * 148 + 30)], SKY, 6)
    for i, (t, st, b, g) in enumerate(steps):
        y0 = y + i * 148
        now = st == "NOW"
        p.num(railx, y0 + 30, i + 1, 26, fill=NAVY if i < 2 else WHITE, col=WHITE if i < 2 else NAVY, size=24)
        if i >= 2:
            p.ell(railx, y0 + 30, 26, outline=NAVY, w=3)
        p.rect(170, y0, 1170, y0 + 130, fill=LIGHT if now else PALE, outline=BLUE if now else SKY, w=3 if now else 2, r=14)
        p.text(195, y0 + 14, t, 20, True, NAVY, maxw=720)
        p.pill(1170 - 25 - 105, y0 + 14, st, NAVY if now else (MID if st == "NEXT" else WHITE), WHITE if st != "PLANNED" else BLUE, 13, 14, 28, outline=None if st != "PLANNED" else BLUE)
        p.text(195, y0 + 50, b, 15, False, INK, maxw=960, lh=1.4)
        p.text(195, y0 + 98, g, 14, True, BLUE, maxw=960)
    # workflow at the pilot
    p.text(70, 1240, "What happens at the pilot when an alert is raised", 22, True, NAVY)
    wf = ["Alert\nraised", "Parcel\nheld", "Inspected\nby a person", "Repacked, or\nsender told", "Outcome\nrecorded"]
    for i, t in enumerate(wf):
        x0 = 70 + i * 222
        p.rect(x0, 1290, x0 + 190, 1390, fill=NAVY if i != 2 else MID, r=14)
        p.text(x0 + 95, 1317, t, 17, True, WHITE, "c", lh=1.3)
        if i < 4:
            p.arrow([(x0 + 194, 1340), (x0 + 218, 1340)], BLUE, 3, 11)
    p.arrow([(1015, 1394), (1015, 1430), (165, 1430), (165, 1394)], MID, 3, 12, dash=(9, 6))
    p.text(590, 1440, "Recorded outcomes feed back into the system's training", 14, True, MID, "c")
    p.card(70, 1500, 1170, 1650, None, None, fill=PALE)
    p.text(95, 1518, "Why the rollout is gradual", 18, True, NAVY)
    p.text(95, 1548, "Results on sample footage cannot show how the system behaves on this site. Shadow mode lets us measure false alarms "
           "without disturbing anyone. The pilot on one dock shows whether staff act on the alerts. Only then are all docks switched on.",
           15, False, INK, maxw=1040, lh=1.45)
    return p


def p9():
    p = Pg()
    p.header(10, "Progress: what has been done", "Status of all 25 build steps, as recorded on 21 December 2026", TOTAL)
    # overall bar
    p.text(70, 160, "Overall", 22, True, NAVY)
    p.rect(70, 200, 1170, 246, fill=LIGHT, r=23)
    p.rect(70, 200, 70 + 1100 * 7 / 25, 246, fill=NAVY, r=23)
    p.text(70 + 1100 * 7 / 25 / 2, 211, "7 done", 18, True, WHITE, "c")
    p.text(70 + 1100 * (7 + 18 / 2) / 25 * 1.0 + 40, 211, "18 still to do", 18, True, NAVY, "c")
    p.text(70, 258, "Everything finished so far is software built and tested on sample footage. Nothing has run on the real site yet.", 14, False, GREY)

    phases = [
        ("0  Foundation", [("P0.1 Version control", "wait"), ("P0.2 Choose detector", "done"), ("P0.3 Shared record formats", "done")]),
        ("1  Camera wall, detect and track", [("P1.1 Video sources", "done"), ("P1.2 Detect and track", "done"), ("P1.3 Event store", "done"), ("P1.4 Dashboard", "done")]),
        ("2  Throw and drop", [("P2.1 Fast parcel detector", "todo"), ("P2.2 Throw logic", "done"), ("P2.3 Real throw test", "todo"), ("P2.4 Learned classifier, if needed", "todo")]),
        ("3  Hazardous stacking", [("P3.1 Stack geometry", "todo"), ("P3.2 Staged stack test", "todo"), ("P3.3 Stacking second opinion", "todo")]),
        ("4  Damage at the scan point", [("P4.1 Damage baseline", "wait"), ("P4.2 Staged damage test", "todo"), ("P4.3 Best frames and voting", "todo"), ("P4.4 Damage second opinion", "todo")]),
        ("5  Connect the site", [("P5.1 Camera audit", "todo"), ("P5.2 Live NVR", "todo"), ("P5.3 Load test", "todo"), ("P5.4 Parcel identity", "todo")]),
        ("6  Shadow, pilot, scale", [("P6.1 Shadow mode", "todo"), ("P6.2 Pilot", "todo"), ("P6.3 Scale", "todo")]),
    ]
    y = 305
    for name, tasks in phases:
        done = sum(1 for _, s in tasks if s == "done")
        # measure chips
        x, rows = 400, 1
        pos = []
        yy = 0
        for lab, st in tasks:
            wd = font(14, True).getlength(lab) / S + 28
            if x + wd > 1160:
                x = 400
                yy += 40
            pos.append((x, yy, wd, lab, st))
            x += wd + 8
        nh = p.textheight(name, 17, 280, 1.38, True)
        h = max(84, yy + 60, nh + 62)
        p.rect(70, y, 1170, y + h, fill=PALE, outline=SKY, r=12)
        p.text(90, y + 12, name, 17, True, NAVY, maxw=280)
        # mini bar
        p.rect(90, y + h - 26, 300, y + h - 14, fill=LIGHT, r=6)
        if done:
            p.rect(90, y + h - 26, 90 + 210 * done / len(tasks), y + h - 14, fill=NAVY, r=6)
        p.text(310, y + h - 31, f"{done}/{len(tasks)}", 14, True, NAVY)
        for (cx, cy, wd, lab, st) in pos:
            ty = y + 12 + cy
            if st == "done":
                p.rect(cx, ty, cx + wd, ty + 32, fill=NAVY, r=16)
                p.text(cx + wd / 2, ty + 7, lab, 14, True, WHITE, "c")
            elif st == "wait":
                p.rect(cx, ty, cx + wd, ty + 32, fill=WHITE, r=16)
                p.drect(cx, ty, cx + wd, ty + 32, BLUE, 2, (5, 4))
                p.text(cx + wd / 2, ty + 7, lab, 14, True, NAVY, "c")
            else:
                p.rect(cx, ty, cx + wd, ty + 32, fill=WHITE, outline=SKY, w=2, r=16)
                p.text(cx + wd / 2, ty + 7, lab, 14, True, GREY, "c")
        y += h + 12
    # legend
    p.rect(70, y + 6, 98, y + 28, fill=NAVY, r=11)
    p.text(108, y + 8, "Finished", 14, False, INK)
    p.rect(230, y + 6, 258, y + 28, fill=WHITE, outline=SKY, w=2, r=11)
    p.text(268, y + 8, "Not started", 14, False, INK)
    p.rect(420, y + 6, 448, y + 28, fill=WHITE, r=11)
    p.drect(420, y + 6, 448, y + 28, BLUE, 2, (4, 3))
    p.text(458, y + 8, "Waiting for the owner's yes", 14, False, INK)
    y += 50
    p.text(70, y, "What the seven finished steps give us", 20, True, NAVY)
    y += 36
    done_list = [
        ("P0.2", "Compared three detectors on 22 labelled frames and chose one for people and one for parcels."),
        ("P0.3", "Agreed the shared record formats and the camera list, with automatic tests."),
        ("P1.1", "Video reading works: frame times match on all 11 clips. Reconnecting a live stream works in a local test."),
        ("P1.2", "All 11 clips processed at 31.7 pictures a second on one laptop. Numbers sometimes swap when people cross."),
        ("P1.3", "Alerts are saved with an 11-second evidence clip. Confirm and reject work. Tested on made-up alerts."),
        ("P1.4", "A dashboard plays all 11 cameras at once and lets a reviewer confirm or reject an alert."),
        ("P2.2", "Throw and drop rules written and tested on simulated paths only, not yet on real video."),
    ]
    for tag, t in done_list:
        p.pill(70, y, tag, NAVY, WHITE, 13, 12, 26)
        yy = p.text(145, y + 2, t, 14, False, INK, maxw=1020, lh=1.3)
        y = max(y + 36, yy + 8)
    # journey marker
    y += 24
    p.text(70, y, "Where we are on the road to the real site", 20, True, NAVY)
    y += 100
    labs = ["Build on\nrecorded video", "Staged\ntests", "Connect\nthe site", "Load\ntest", "Shadow\nmode", "Pilot", "All\ndocks"]
    p.line([(130, y), (1110, y)], SKY, 6)
    for i, l in enumerate(labs):
        cx = 130 + i * 163
        p.ell(cx, y, 15, fill=NAVY if i == 0 else WHITE, outline=NAVY, w=3)
        p.text(cx, y + 26, l, 13, True, NAVY, "c", lh=1.25)
    p.text(130, y - 56, "WE ARE HERE", 13, True, BLUE, "c")
    p.arrow([(130, y - 34), (130, y - 18)], BLUE, 3, 9)
    p.text(70, y + 96, "Two steps wait for the owner's yes: P0.1 (start version control) and P4.1 (download a 6.4 GB public damage dataset).", 14, False, GREY, maxw=1100)
    return p


def hbar(p, x, y, w, label, val, mx, col, rt, lab_w=250, h=26):
    p.text(x, y + 3, label, 13, False, INK)
    bx = x + lab_w
    p.rect(bx, y, bx + w, y + h, fill=LIGHT, r=6)
    p.rect(bx, y, bx + w * val / mx, y + h, fill=col, r=6)
    p.text(bx + w * val / mx + 8, y + 4, rt, 13, True, NAVY)


def p10():
    p = Pg()
    p.header(11, "Results so far", "Measured numbers, with the data they came from. None are from the real site", TOTAL)
    tiles = [("11 of 11", "sample camera clips processed"), ("31.7", "pictures a second on one laptop, one camera at a time"),
             ("0", "frames dropped with 11 cameras playing together"), ("133", "automatic tests passing")]
    for i, (a, b) in enumerate(tiles):
        x0 = 70 + i * 280
        p.rect(x0, 160, x0 + 260, 290, fill=NAVY, r=14)
        p.text(x0 + 130, 175, a, 32, True, WHITE, "c")
        p.text(x0 + 130, 225, b, 13, False, SKY, "c", maxw=230, lh=1.3)

    p.text(70, 320, "Finding people: accuracy by detector", 19, True, NAVY)
    p.text(70, 346, "Higher is better. 1.0 is perfect. Test set: 14 frames, 48 people.", 13, False, GREY)
    rows = [("Grounding DINO tiny", 0.77, "877 ms"), ("Grounding DINO, tiled", 0.82, "3,987 ms"), ("OWLv2", 0.94, "595 ms"),
            ("OWLv2, tiled", 0.91, "2,551 ms"), ("RT-DETRv2 (chosen)", 0.88, "47 ms")]
    for i, (l, v, ms) in enumerate(rows):
        hbar(p, 70, 385 + i * 40, 520, l, v, 1.0, NAVY if "chosen" in l else MID, f"{v:.2f}  ({ms})", 200)
    p.text(70, 600, "The chosen detector is slightly less accurate than OWLv2 but 13 times faster.", 13, True, BLUE, maxw=1050)

    p.text(70, 650, "Finding parcels: accuracy by detector", 19, True, NAVY)
    p.text(70, 676, "Test set: 14 frames, 136 parcels. Parcels are much harder than people.", 13, False, GREY)
    rows = [("Grounding DINO tiny", 0.48), ("Grounding DINO, tiled", 0.48), ("OWLv2", 0.45), ("OWLv2, tiled (chosen)", 0.52)]
    for i, (l, v) in enumerate(rows):
        hbar(p, 70, 715 + i * 40, 520, l, v, 1.0, NAVY if "chosen" in l else MID, f"{v:.2f}", 220)
    p.text(70, 880, "About 6 in 10 parcel boxes drawn are wrong and 1 in 4 cartons is missed. Parcel boxes will need hand correction "
           "before a faster detector is trained.", 13, True, BLUE, maxw=1050)

    p.text(70, 960, "Throw detection on simulated paths", 19, True, NAVY)
    p.text(70, 984, "Share of simulated falls that were flagged (average of six fall types), and false alarms on quick placing. Computer-made paths, not video.", 13, False, GREY, maxw=1050)
    # grouped bars
    cx0, cy0, ch = 110, 1262, 160
    p.line([(cx0 - 20, cy0), (cx0 + 520, cy0)], GREY, 2)
    data = [("5 per sec", 66, 8), ("10 per sec", 97, 5), ("15 per sec", 99, 8), ("30 per sec", 99, 8)]
    for i, (l, a, b) in enumerate(data):
        x = cx0 + i * 130
        p.rect(x, cy0 - ch * a / 100, x + 40, cy0, fill=NAVY, r=4)
        p.rect(x + 46, cy0 - ch * b / 100, x + 86, cy0, fill=SKY, r=4)
        p.text(x + 20, cy0 - ch * a / 100 - 22, f"{a}%", 13, True, NAVY, "c")
        p.text(x + 66, cy0 - ch * b / 100 - 22, f"{b}%", 13, True, BLUE, "c")
        p.text(x + 43, cy0 + 8, l, 12, False, INK, "c")
    p.rect(110, 1048, 128, 1066, fill=NAVY, r=3)
    p.text(134, 1049, "Falls flagged", 13, False, INK)
    p.rect(270, 1048, 288, 1066, fill=SKY, r=3)
    p.text(294, 1049, "Quick placing wrongly flagged", 13, False, INK)
    p.text(670, 1075, "What this tells us", 17, True, NAVY)
    p.text(670, 1105, "The rules work well from 10 to 15 pictures a second and poorly at 5. We will therefore ask for 15 or more.\n\n"
           "This holds only if the tracker keeps one number on a flying parcel. The current tracker loses it, so a faster parcel detector and a better tracker are the next work.",
           14, False, INK, maxw=500, lh=1.45)

    # screenshot
    im = Image.open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "log", "P1.4-wall.png")).convert("RGB")
    tw = 700
    from PIL import ImageDraw
    ImageDraw.Draw(im).rectangle((0, 0, 150, 40), fill=(17, 20, 24))
    im = im.crop((0, 0, 1440, 650))
    th = int(im.height * tw / im.width)
    sh = im.resize((tw * S, th * S), Image.LANCZOS)
    p.rect(66, 1322, 70 + tw + 4, 1326 + th + 4, fill=SKY, r=4)
    p.im.paste(sh, (70 * S, 1326 * S))
    p.text(795, 1340, "The review dashboard", 17, True, NAVY)
    p.text(795, 1370, "All 11 sample cameras playing together. Boxes mark people. Faces are pixelated as a best-effort measure. "
           "The footage is a public dataset from NVIDIA.", 13, False, INK, maxw=375, lh=1.4)
    p.text(795, 1480, "Alerts shown in the dashboard during testing were made up to test the screens.", 13, True, BLUE, maxw=375, lh=1.4)
    return p


def p11():
    p = Pg()
    p.header(12, "What comes next, and what we need", "Planned work, the targets we will judge it by, and the help we need from the site", TOTAL)
    p.text(70, 160, "What blocks what", 24, True, NAVY)
    # dependency diagram
    def node(x0, y0, x1, y1, t, fill=PALE, col=NAVY, outline=SKY):
        p.rect(x0, y0, x1, y1, fill=fill, outline=outline, w=2, r=12)
        p.text((x0 + x1) / 2, y0 + (y1 - y0) / 2 - 10 * (t.count("\n") + 1) * 1.0, t, 14, True, col, "c", lh=1.3)
    node(70, 220, 330, 330, "Staged clips\n(we film them)", NAVY, WHITE, NAVY)
    for i, t in enumerate(["Real throw test", "Staged stack test", "Staged damage test"]):
        y0 = 205 + i * 62
        node(510, y0, 760, y0 + 48, t)
        p.arrow([(332, 275), (420, 275), (420, y0 + 24), (508, y0 + 24)], BLUE, 3, 11)
    node(70, 420, 330, 530, "Camera access and\nworker notice", NAVY, WHITE, NAVY)
    node(510, 420, 760, 468, "Camera audit")
    node(510, 482, 760, 530, "Live NVR")
    p.arrow([(332, 475), (420, 475), (420, 444), (508, 444)], BLUE, 3, 11)
    p.arrow([(332, 475), (420, 475), (420, 506), (508, 506)], BLUE, 3, 11)
    node(900, 330, 1170, 430, "Shadow mode\n(4 weeks)", LIGHT, NAVY, BLUE)
    p.arrow([(762, 270), (830, 270), (830, 365), (898, 365)], BLUE, 3, 11)
    p.arrow([(762, 506), (830, 506), (830, 395), (898, 395)], BLUE, 3, 11)
    p.text(70, 560, "Next software steps: the fast parcel detector (needed to follow thrown parcels) and the stack geometry checks. "
           "Both can start now. Neither needs anything from the site.", 15, False, INK, maxw=1100, lh=1.45)

    p.text(70, 640, "Targets we will judge the system by", 24, True, NAVY)
    hdr = ["", "On staged or open data", "On real site data"]
    cols = [70, 330, 760]
    rows = [("Throw or drop", "8 in 10 caught; no more than 1 in 10 normal clips flagged", "8 in 10 alerts correct"),
            ("Hazardous stacking", "8 in 10 staged bad stacks flagged", "8 in 10 alerts correct"),
            ("Damage at scan point", "8 in 10 damaged boxes caught; no more than 1 in 10 intact boxes flagged", "8 in 10 alerts correct"),
            ("Alert delay", "not applicable", "Throw: under 10 seconds. Damage: before the parcel is loaded")]
    p.rect(70, 690, 1170, 730, fill=NAVY, r=10)
    for c, h_ in zip(cols, hdr):
        p.text(c + 14, 701, h_, 14, True, WHITE)
    y = 736
    for i, r in enumerate(rows):
        hh = max(p.textheight(r[1], 13, 400), p.textheight(r[2], 13, 380)) + 22
        p.rect(70, y, 1170, y + hh, fill=PALE if i % 2 == 0 else WHITE, outline=SKY, w=1)
        p.text(84, y + 11, r[0], 14, True, NAVY, maxw=235)
        p.text(344, y + 11, r[1], 13, False, INK, maxw=400, lh=1.38)
        p.text(774, y + 11, r[2], 13, False, INK, maxw=380, lh=1.38)
        y += hh
    p.text(70, y + 8, "These targets are proposals. The owner is asked to confirm them.", 13, True, BLUE)

    y += 60
    p.text(70, y, "What we need from the warehouse", 24, True, NAVY)
    y += 46
    needs = [("1", "Camera settings", "Read each camera's frame rate, picture size and bitrate from the recorder. We want at least 15 frames a second."),
             ("2", "Staged clips", "Film throws, drops, stacks and damaged boxes by the staging guide. This unlocks the most work."),
             ("3", "Site footage or access", "10 to 15 minutes of busy footage per camera at original quality, or network access to the recorder."),
             ("4", "Barcode scan sample", "How scans are stored, and an example export with time, station and parcel number."),
             ("5", "A server choice", "Chosen after we measure how much computing 15 streams need."),
             ("6", "Worker notice and legal check", "Tell workers about the system and check local labour and privacy rules before any site footage is used."),
             ("7", "Two decisions", "Confirm the targets above, and decide whether a cloud AI service may ever see flagged pictures.")]
    for i, (n, t, b) in enumerate(needs):
        col = i % 2
        row = i // 2
        x0 = 70 + col * 560
        y0 = y + row * 128
        if i == 6:
            x0 = 70
        wdt = 540 if i != 6 else 1100
        p.rect(x0, y0, x0 + wdt, y0 + 112, fill=PALE, outline=SKY, r=12)
        p.num(x0 + 34, y0 + 36, n, 18, size=17)
        p.text(x0 + 66, y0 + 14, t, 16, True, NAVY, maxw=460)
        p.text(x0 + 66, y0 + 42, b, 13, False, INK, maxw=wdt - 80, lh=1.35)
    return p


def p12():
    p = Pg()
    p.header(13, "Safeguards and limits", "How people are protected, and what the cameras cannot do", TOTAL)
    p.text(70, 160, "Safeguards built into the design", 24, True, NAVY)
    sg = [("lock", "Frames stay on this computer", "No picture leaves the machine, not even to a cloud AI service, until the owner decides."),
          ("person", "No face recognition", "The system never identifies workers. It only finds where people are."),
          ("monitor", "A person decides", "Alerts go to a human reviewer, never straight to discipline."),
          ("camera", "Faces are pixelated in clips", "Head areas are blurred in saved clips. This is best effort; a person the detector misses is not blurred."),
          ("server", "Passwords kept apart", "Recorder passwords are stored in a protected settings file, never in code, notes or chat."),
          ("parcel", "Licences checked", "Only models and data that may be used commercially are chosen, so the work can be used in a business.")]
    for i, (ic, t, b) in enumerate(sg):
        col, row = i % 2, i // 2
        x0, y0 = 70 + col * 560, 215 + row * 150
        p.rect(x0, y0, x0 + 540, y0 + 132, fill=PALE, outline=SKY, r=14)
        getattr(p, ic)(x0 + 58, y0 + 58, 0.95 if ic != "person" else 0.9)
        p.text(x0 + 120, y0 + 16, t, 16, True, NAVY, maxw=400)
        p.text(x0 + 120, y0 + 46, b, 13, False, INK, maxw=400, lh=1.38)

    p.text(70, 690, "What the cameras cannot do", 24, True, NAVY)
    lim = [("The underside of a parcel", "A camera cannot see the bottom or the side facing a wall."),
           ("Damage inside a box", "Only the outside can be seen. Crushed contents may not show."),
           ("Small damage from far away", "A wide camera lacks the pixels. Close views are needed."),
           ("Hidden or blocked parcels", "A parcel behind a person or another parcel cannot be judged.")]
    for i, (t, b) in enumerate(lim):
        col, row = i % 2, i // 2
        x0, y0 = 70 + col * 560, 745 + row * 120
        p.rect(x0, y0, x0 + 540, y0 + 104, fill=WHITE, outline=SKY, r=12)
        p.cross(x0 + 34, y0 + 34, 16, MID)
        p.text(x0 + 64, y0 + 16, t, 15, True, NAVY, maxw=460)
        p.text(x0 + 64, y0 + 44, b, 13, False, INK, maxw=460, lh=1.38)

    p.text(70, 1010, "How far the results can be trusted today", 24, True, NAVY)
    trust = [("The numbers are not from the real site", "They come from 11 public clips, 22 labelled frames and computer-made paths. Real accuracy will be known only after site footage is tested."),
             ("The labels were not checked by a person", "The correct answers used to score the detectors were marked by the AI assistant by eye. A person should spot-check them."),
             ("The test sets are small", "The people test has 48 people and the parcel test 136 parcels, many seen twice. These are rough guides, not final figures."),
             ("Sample footage is mostly still", "Parcels hardly move in the clips, so throw and drop rules have not been tested on real video yet."),
             ("Test and tuning data are kept apart", "Settings are never tuned on the test set. Splits are by recording day or session, never by single picture.")]
    y = 1060
    for t, b in trust:
        p.ell(88, y + 14, 6, fill=BLUE)
        p.text(110, y, t, 17, True, NAVY, maxw=1050)
        yy = p.text(110, y + 28, b, 14, False, INK, maxw=1050, lh=1.4)
        y = yy + 22
    p.card(70, 1520, 1170, 1650, None, None, fill=LIGHT)
    p.text(95, 1540, "In short", 18, True, NAVY)
    p.text(95, 1570, "An alert is a prompt for a person to look, not a finding of fault. The system is a second pair of eyes for the "
           "warehouse team, and its limits are stated openly so that nobody relies on it more than the evidence supports.", 15, False, INK, maxw=1040, lh=1.45)
    return p


def p13():
    p = Pg()
    p.header(14, "Plain-English glossary", "The technical words used in this document", TOTAL)
    gl = [("CCTV", "Closed-circuit television: the security cameras already fixed in the warehouse."),
          ("NVR", "Network video recorder. The box that receives and stores the video from all the cameras."),
          ("Frame", "One still picture taken from a video. A video is many frames shown quickly."),
          ("Frame rate (fps)", "How many frames are recorded each second. More frames show fast movement better."),
          ("RTSP", "A standard way to receive live video from a camera or recorder over a network."),
          ("Detector", "A program that finds objects, such as people and parcels, in a picture and draws a box around each."),
          ("Tracker", "A program that gives each detected object a number and follows it from frame to frame."),
          ("Event", "One alert raised by the system: its type, time, score, a short reason and a video clip."),
          ("Precision and recall", "Of the alerts raised, how many were right (precision). Of the real problems, how many were found (recall)."),
          ("F1 score", "One number from 0 to 1 that combines precision and recall. Higher is better."),
          ("Staged clips", "Videos we film on purpose, with colleagues throwing, dropping or stacking empty boxes."),
          ("Simulated", "Computer-made movement paths used to test rules before real video exists."),
          ("Shadow mode", "The system runs live, but only a reviewer sees its alerts. It changes nothing on the floor."),
          ("Pilot", "A trial on one loading dock before the whole warehouse uses the system."),
          ("VLM", "Vision-language model: an AI that looks at a picture and answers questions about it in words."),
          ("GPU server", "A computer with a powerful graphics card, needed to run the detectors on many cameras at once.")]
    y = 165
    for i, (a, b) in enumerate(gl):
        col, row = i % 2, i // 2
        x0, y0 = 70 + col * 560, 165 + row * 184
        p.rect(x0, y0, x0 + 540, y0 + 168, fill=PALE if (row % 2 == 0) else WHITE, outline=SKY, r=12)
        p.text(x0 + 22, y0 + 18, a, 20, True, BLUE)
        p.text(x0 + 22, y0 + 58, b, 16, False, INK, maxw=496, lh=1.45)
    return p


def p7b():
    p = Pg()
    p.header(8, "Models and training: what we use and how we will train", "Which computer-vision models do which job, and the plan for teaching them", TOTAL)
    p.text(70, 160, "A. The models", 24, True, NAVY)
    cols = [70, 250, 560, 700, 960]
    heads = ["Job", "Model", "Licence", "Training needed?", "Status"]
    p.rect(70, 205, 1170, 243, fill=NAVY, r=10)
    for c, h_ in zip(cols, heads):
        p.text(c + 10, 215, h_, 14, True, WHITE)
    rows = [("People", "RT-DETRv2 (r18)", "Apache 2.0", "No. Used as it is", "In use"),
            ("Parcels, slow (for labelling)", "OWLv2 base, on image tiles", "Apache 2.0", "No. Finds objects from a text description", "In use"),
            ("Parcels, fast (for throws)", "RT-DETRv2 (r18) fine-tuned. Fallbacks: D-FINE, YOLOX", "Apache 2.0", "Yes. Fine-tune on hand-corrected boxes", "Planned (P2.1)"),
            ("Tracking", "Our own overlap-matching code", "Own code", "No", "In use"),
            ("Throw and drop", "Rules applied to the tracks", "Own code", "No. A learned model only if the rules miss the target", "Built, simulated only"),
            ("Stacking", "Geometry rules. Optional second opinion", "Own code", "Not at first", "Planned (P3.1)"),
            ("Damage", "Frozen DINOv2 plus a small classifier", "Apache 2.0", "Yes, lightly. Public TAMPAR data, then our staged boxes", "Planned (P4.1)")]
    y = 243
    for i, r in enumerate(rows):
        hh = 62
        p.rect(70, y, 1170, y + hh, fill=PALE if i % 2 == 0 else WHITE, outline=SKY, w=1)
        widths = [165, 300, 125, 250, 200]
        for k, (c, t) in enumerate(zip(cols, r)):
            if k == 4:
                train = "Planned" in t
                p.pill(c + 10, y + 16, t, WHITE if train else NAVY, BLUE if train else WHITE, 12, 12, 28, outline=BLUE if train else None)
            else:
                p.text(c + 10, y + 10, t, 13, k == 0, NAVY if k == 0 else INK, maxw=widths[k] - 12, lh=1.3)
        y += hh
    p.text(70, y + 10, "Licences are checked again before any model is added. Models under AGPL, GPL or non-commercial terms are avoided.", 13, False, GREY, maxw=1100)

    y0 = 770
    p.text(70, y0, "B. How a model is trained", 24, True, NAVY)
    steps = [("Collect video", "Staged clips and public data first; site footage later"),
             ("Auto-label", "OWLv2 draws first-draft boxes"),
             ("Correct by hand", "A person fixes the boxes. The slowest step"),
             ("Split by day", "Train, tune and test sets are split by recording day or session, never by single frame"),
             ("Fine-tune", "Start from pretrained weights and train on the corrected boxes"),
             ("Test once", "On cameras and days never used for training. Compare with the slow model"),
             ("Study failures", "List each miss by cause, then add examples of that case"),
             ("Retrain", "Confirmed and rejected alerts become new training data")]
    for i, (t, b) in enumerate(steps):
        row, col = i // 4, i % 4
        x0 = 70 + col * 280
        yy = y0 + 50 + row * 215
        p.rect(x0, yy, x0 + 250, yy + 180, fill=PALE if i != 4 else LIGHT, outline=SKY if i != 4 else BLUE, w=2, r=14)
        p.num(x0 + 32, yy + 32, i + 1, 18, size=17)
        p.text(x0 + 62, yy + 22, t, 16, True, NAVY, maxw=180)
        p.text(x0 + 18, yy + 66, b, 13, False, INK, maxw=216, lh=1.4)
        if col < 3:
            p.arrow([(x0 + 253, yy + 90), (x0 + 277, yy + 90)], BLUE, 3, 10)
    p.arrow([(1045, y0 + 50 + 182), (1045, y0 + 50 + 196), (195, y0 + 50 + 196), (195, y0 + 50 + 214)], MID, 3, 10, dash=(9, 6))

    y1 = 1305
    p.text(70, y1, "C. Where training runs", 24, True, NAVY)
    hw = [("Main laptop (M1 Pro, 32 GB)", "Fine-tuning the fast parcel detector. Uses Apple's graphics backend (mps)."),
          ("Smaller laptop (16 GB, for example MacBook Air M3)", "Damage classifier, labelling and light jobs. Long runs may throttle. Not yet measured."),
          ("Rented graphics server", "Only for public and staged data. Site pictures stay on our own machines until the cloud decision (D-07).")]
    for i, (t, b) in enumerate(hw):
        x0 = 70 + i * 372
        p.rect(x0, y1 + 48, x0 + 352, y1 + 200, fill=PALE, outline=SKY, r=12)
        p.text(x0 + 16, y1 + 62, t, 14, True, NAVY, maxw=320, lh=1.3)
        p.text(x0 + 16, y1 + 110, b, 12, False, INK, maxw=322, lh=1.4)
    p.card(70, y1 + 220, 1170, 1650, None, None, fill=LIGHT)
    p.text(95, y1 + 234, "When training counts as finished", 16, True, NAVY)
    p.text(95, y1 + 260, "Fast parcel detector: recall within 5 points of the slow model on held-out cameras, at 15 frames a second or more on one stream. "
           "Damage classifier: at least 8 in 10 damaged staged boxes caught, with no more than 1 in 10 intact boxes flagged. "
           "No special fine-tuning toolkit is needed; standard PyTorch and Hugging Face libraries are enough.", 13, False, INK, maxw=1040, lh=1.4)
    return p
