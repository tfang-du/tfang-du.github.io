"""Figures 2 to 8 as real text and inline SVG. build.py reads FIGURES.

Each entry is number: (title, line under the title, drawing, source line).
Colours are the c-* and f-* classes in style.css. The restaurant and the
timeline have one drawing for wide screens and another for phones.
"""

# ---------- Shared parts ----------


def svg(size, w, h, body):
    return '<svg class="%s" viewBox="0 0 %d %d">%s</svg>' % (size, w, h, body)


def text(x, y, size, words, fill="f-ink", anchor="middle", weight=700):
    return '<text x="%g" y="%g" font-size="%d" font-weight="%d" text-anchor="%s" class="%s">%s</text>' % (
        x, y, size, weight, anchor, fill, words)


def dots(n, on, color):
    return '<div class="dots %s">%s%s</div>' % (color, "<i></i>" * on, '<i class="off"></i>' * (n - on))


# ---------- 2: what is in the 421 tasks ----------

GROUPS = [
    ("No interruption", 111), ("The user changes the plan", 105),
    ("The user hesitates or rewords the request", 60), ("Side talk or background speech", 60),
    ("A quick question or an “mm-hmm”", 55), ("The user asks it to stop", 30),
]
assert sum(n for _, n in GROUPS) == 421
tasks = '<div class="bars">%s</div>' % "".join(
    '<div class="bar%s"><span>%s</span><div><i style="--n:%.4f"></i><b>%d</b></div></div>'
    % (" key" if i == len(GROUPS) - 1 else "", name, n / GROUPS[0][1], n)
    for i, (name, n) in enumerate(GROUPS))

# ---------- 3: 26 of 30 against 4 of 30 ----------

score = lambda name, n: (
    '<div class="score"><strong>%s</strong>%s<span><b>%d</b> of 30</span></div>' % (name, dots(30, n, "c-blue"), n))
stop_test = (
    '<div class="legend c-blue"><span><i></i>Passed</span><span><i class="off"></i>Failed</span></div>'
    + score("GPT-Realtime 2.1", 26) + score("GPT-Live 1.1 (Astra)", 4))

# ---------- 4: 26, 25, 24 ----------

step = lambda n, words: (
    '<div class="step"><b>%d</b><div><strong>%s</strong>%s</div></div>' % (n, words, dots(26, n, "c-orange")))
heard = (
    step(26, "“stop” tasks failed")
    + step(25, "had a clear “stop” request in the written transcript")
    + step(24, "were followed by a command that could change something"))

# ---------- 5: the restaurant ----------

WAITER = (
    '<path d="M-41 34 C-46 -4 -18 -10 6 -8 C30 -6 44 8 41 34 C34 22 30 10 10 8 C-10 12 -32 14 -41 34 Z" fill="#292524"/>'
    '<path d="M-18 88 L0 170 L18 88 Z" fill="#fff"/>'
    '<path d="M0 100 L-20 90 L-20 112 Z M0 100 L20 90 L20 112 Z" class="f-ink"/>')
CHEF = (
    '<path d="M-32 14 L-32 -14 C-56 -18 -50 -52 -24 -46 C-14 -66 16 -66 24 -46 C50 -52 56 -18 32 -14 L32 14 Z" '
    'fill="#fff" stroke="#1c1917" stroke-width="4" stroke-linejoin="round"/>')
DINER = '<path d="M-41 36 C-44 -6 -20 -12 0 -12 C22 -12 44 -4 41 36 C32 16 14 12 -4 13 C-22 14 -34 20 -41 36 Z" fill="#4a3426"/>'


def person(x, y, color, extra):
    """Head and shoulders, about 130 wide and 170 tall, centred on x."""
    return (
        '<g transform="translate(%g,%g)"><path d="M-66 170 C-66 105 -38 88 0 88 C38 88 66 105 66 170 Z" fill="%s"/>'
        '<circle cy="42" r="40" fill="#f3c9a5"/><circle cx="-13" cy="40" r="4.5" class="f-ink"/><circle cx="13" cy="40" r="4.5" class="f-ink"/>'
        '<path d="M-12 57 Q0 66 12 57" stroke="#1c1917" stroke-width="4" fill="none" stroke-linecap="round"/>%s</g>' % (x, y, color, extra))


def bubble(x, y, w, words, size, fill):
    """A speech bubble centred on x with its tail pointing down."""
    return (
        '<rect x="%g" y="%g" width="%g" height="82" rx="22" class="%s"/><path d="M%g %g l14 26 l16 -26 Z" class="%s"/>'
        % (x - w / 2, y, w, fill, x - 14, y + 80, fill) + text(x, y + 41 + size * .35, size, words, "f-white"))


def steak(x, y):
    flame = '<path d="M%g 30 c3 16 17 22 14 38 c-3 14 -25 14 -28 0 c-2 -14 9 -20 14 -38 Z" class="f-orange"/>'
    return (
        '<g transform="translate(%g,%g)"><ellipse rx="54" ry="22" fill="#7c2d12"/><ellipse cx="-6" cy="-5" rx="34" ry="10" fill="#b45309"/>'
        '<path d="M-60 22 H62" stroke="#1c1917" stroke-width="7" stroke-linecap="round"/>%s</g>'
        % (x, y, "".join(flame % dx for dx in (-32, 0, 32))))


def panel(x, y, w, h, fill):
    return '<rect x="%g" y="%g" width="%g" height="%g" rx="28" fill="%s"/>' % (x, y, w, h, fill)


def arrow(x1, x2, y):
    return '<path d="M%g %g H%g" stroke="#1c1917" stroke-width="6"/><path d="M%g %g l20 12 l-20 12 Z" class="f-ink"/>' % (
        x1, y, x2 - 16, x2 - 20, y - 12)


def question(x, y):
    return '<circle cx="%g" cy="%g" r="36" fill="#fff" stroke="#c2410c" stroke-width="7"/>' % (x, y) + text(x, y + 18, 50, "?", "f-orange")


VOICE, WORK = "The voice: talks with you", "The work: still going?"
restaurant = svg("wide-only", 1080, 402, (
    panel(0, 0, 690, 344, "#dfe8ff") + panel(770, 0, 310, 344, "#ffe1cc")
    + person(142, 158, "#0f766e", DINER) + bubble(150, 28, 260, "Wait, no steak!", 29, "f-ink")
    + person(520, 158, "#1d4ed8", WAITER) + bubble(520, 28, 196, "Of course.", 29, "f-blue")
    + arrow(238, 420, 280)
    + person(858, 144, "#a8a29e", CHEF) + steak(990, 222) + question(730, 172)
    + text(345, 390, 29, VOICE) + text(925, 390, 29, WORK)
)) + svg("phone-only", 702, 846, (
    panel(0, 0, 702, 344, "#dfe8ff") + panel(0, 480, 702, 300, "#ffe1cc")
    + person(166, 158, "#0f766e", DINER) + bubble(166, 28, 288, "Wait, no steak!", 32, "f-ink")
    + person(544, 158, "#1d4ed8", WAITER) + bubble(544, 28, 218, "Of course.", 32, "f-blue")
    + arrow(262, 444, 280)
    + text(351, 388, 32, VOICE) + question(351, 460)
    + person(240, 584, "#a8a29e", CHEF) + steak(462, 670) + text(351, 826, 32, WORK)
))

# ---------- 6: what did you mean ----------

ICONS = {
    "go": '<circle cx="29" cy="29" r="27" fill="#fff" stroke="#1c1917" stroke-width="4"/><path d="M21 16 L44 29 L21 42 Z" class="f-ink"/>',
    "pause": '<circle cx="29" cy="29" r="27" class="f-blue"/><path d="M18 17 h8 v24 h-8 Z M32 17 h8 v24 h-8 Z" fill="#fff"/>',
    "stop": '<circle cx="29" cy="29" r="27" class="f-orange"/><path d="M18 18 h22 v22 h-22 Z" fill="#fff"/>',
}


def meaning(say, voice, work):
    cell = lambda head, kind, words: (
        '<div class="act"><small>%s</small><span><svg viewBox="0 0 58 58">%s</svg>%s</span></div>' % (head, ICONS[kind], words))
    return '<div class="say"><strong>%s</strong>%s%s</div>' % (say, cell("The voice should", *voice), cell("The work should", *work))


KEEP = ("go", "Keep going")
meant = (
    '<div class="say heads"><span>You say</span><span>The voice should</span><span>The work should</span></div>'
    + meaning("“Mm-hmm.”", ("go", "Keep talking"), KEEP)
    + meaning("“Hang on, someone’s here.”", ("pause", "Pause"), KEEP)
    + meaning("“No, don’t send it!”", ("pause", "Pause"), ("stop", "Don’t send"))
    + '<p class="takeaway">A good agent works out which one you meant.</p>')

# ---------- 7: three questions ----------

card = lambda n, color, question, words: (
    '<div class="card %s"><b>%d</b><div><strong>%s</strong><span>%s</span></div></div>' % (color, n, question, words))
questions = '<div class="cards">%s</div>' % (
    card(1, "c-blue", "What did you mean?", "Stop talking, or stop the work?")
    + card(2, "c-orange", "What’s already done?", "A sent email can’t be unsent by saying sorry.")
    + card(3, "c-ink", "How much did it get to say?", "You may have cut it off before the important part."))

# ---------- 8: walkie-talkie against phone call ----------


def block(x, y, w, h, size, words, fill):
    return '<rect x="%g" y="%g" width="%g" height="%g" rx="14" class="%s"/>' % (x, y, w, h, fill) + text(
        x + w / 2, y + h / 2 + size * .35, size, words, "f-white")


MOMENT = "At this moment, what is already done?"
turns = "".join(
    '<span class="%s" style="flex-grow:%d">%s</span>' % (color, width, words)
    for color, width, words in (("c-teal", 250, "You talk"), ("c-orange", 290, "AI works"), ("c-blue", 230, "AI talks"), ("c-teal", 286, "You talk")))
# Wide: time runs left to right, one row each. Phone: time runs down, one column each.
overlap = svg("wide-only", 1080, 252, (
    "".join(text(0, y, 26, words, anchor="start", weight=400) for y, words in ((38, "You"), (108, "AI’s voice"), (178, "AI’s work")))
    + block(150, 0, 240, 58, 26, "Send it to Sam", "f-teal") + block(750, 0, 130, 58, 26, "Stop!", "f-teal")
    + block(400, 70, 330, 58, 26, "“Sure, on it…”", "f-blue")
    + block(420, 140, 152, 58, 26, "Find file", "f-orange") + block(578, 140, 152, 58, 26, "Write it", "f-orange")
    + block(750, 140, 330, 58, 26, "Send it…", "f-orange")
    + '<path d="M740 0 V212" stroke="#1c1917" stroke-width="5"/>' + text(740, 243, 27, MOMENT)
)) + svg("phone-only", 702, 690, (
    "".join(text(x, 28, 28, words, weight=400) for x, words in ((114, "You"), (351, "AI’s voice"), (588, "AI’s work")))
    + block(0, 48, 228, 120, 28, "Send it to Sam", "f-teal")
    + block(237, 176, 228, 200, 28, "“Sure, on it…”", "f-blue")
    + block(474, 188, 228, 90, 28, "Find file", "f-orange") + block(474, 286, 228, 90, 28, "Write it", "f-orange")
    + text(351, 422, 29, MOMENT) + '<path d="M0 442 H702" stroke="#1c1917" stroke-width="5"/>'
    + block(0, 454, 228, 80, 28, "Stop!", "f-teal") + block(474, 454, 228, 236, 28, "Send it…", "f-orange")
))
timeline = (
    '<p class="label">Before: like a walkie-talkie</p><div class="turns">%s</div>'
    '<p class="label">Now: like a phone call with someone at their desk</p>%s' % (turns, overlap))

STUDY = "Source: DuplexCUA-Bench, arXiv 2612.32416v2"
FIGURES = {
    "2": ("421 web tasks. 30 tested if the AI would stop.", "What happens in each group of tasks, and how many there are",
          tasks, STUDY + ", table 3. English web tasks. Group names simplified."),
    "3": ("Told to stop mid-task, did it?", "How many of the 30 “stop” tasks each system passed",
          stop_test, STUDY + ". English web tasks, human recordings. The two systems are built differently."),
    "4": ("The “stop” was on record. Then what?", "A closer look at the tasks GPT-Live 1.1 (Astra) failed",
          heard, STUDY + ", section 4.2. This is the order of events. It doesn’t show the cause, or that each command ran."),
    "5": ("The waiter nods. Has the kitchen stopped?", "",
          restaurant + '<p class="takeaway">Stopping the voice is not the same as stopping the work.</p>', ""),
    "6": ("Not every interruption means “stop working”", "", meant, ""),
    "7": ("Before it says “canceled,” it should know", "", questions, ""),
    "8": ("From taking turns to all at once", "", timeline, ""),
}
