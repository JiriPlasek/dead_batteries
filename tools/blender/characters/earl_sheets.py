"""Which pictures go on Big Earl's two contact sheets (used by earl_shots.py)."""

CLOSE = "0,.02,1.53"
NOLEGS = "hide=shin_l,shin_r:stumps"
MAIN = [
    ("front", "statue:0"), ("his right side", "statue:-90"), ("back", "statue:180"), ("face", "statue:28:1.55:1.40:0,.02,1.53:25"), ("belt and hand", "statue:14:1.70:.96:0,.02,1.00:25"),
    ("wake 2.13 s", "wake@2.13:25"), ("idle 1.2 s", "idle@1.2:-20"), ("walk 0 s", "walk@0:55"), ("walk 0.45 s", "walk@0.45:55"), ("stomp 0.8 s", "stomp@0.8:-40"),
    ("stomp 1.03 s, hit", "stomp@1.033:-40"), ("stagger 0.27 s", "stagger@0.27:35"), ("laugh 0.9 s", "laugh@0.9:12"), ("gun_draw 0.3 s", "gun_draw@0.3:-60"), ("gun_shoot 0.13 s", "gun_shoot@0.13:-35"),
    ("lasso_spin 0.5 s", "lasso_spin@0.5:15"), ("lasso_low 0.25 s", "lasso_low@0.25:-20"), ("ground_punch 0.55 s", "ground_punch@0.55:-30"), ("ground_punch 0.8 s, hit", "ground_punch@0.8:-60"), ("sweep_kick 0.6 s", "sweep_kick@0.6:-25"),
    ("flick 0.67 s", "flick@0.667:-10"), ("throw 0.7 s", "throw@0.7:-40"), ("throw 0.87 s", "throw@0.867:-28"), ("death 2.1 s", "death@2.1:-50"), ("death, end", "death@4.0:-60:4.6:1.5:0,.75,.45"),
    ("plates off: chest, face, shoulder_l", "idle@0:22:3.0:1.35:0,.02,1.25:26:hide=chest,face,shoulder_l"), ("guts only", "statue:-28:4.6:1.1:0,.05,.92:26:hide=hat,face,chest,belly,back,shoulder_l,shoulder_r,forearm_l,forearm_r,thigh_l,thigh_r,shin_l,shin_r,shell_body,cigarette,revolver"),
    ("legs off: kneel_fall 1.23 s", "kneel_fall@1.233:-60:4.6:1.1:0,.10,.60:26:" + NOLEGS), ("legs off: crawl 0.4 s", "crawl@0.4:-45:4.0:.9:0,.15,.38:26:" + NOLEGS), ("legs off: crawl_slam_r 0.6 s", "crawl_slam_r@0.6:-30:4.0:.9:0,.15,.48:26:" + NOLEGS)]
# game scale is 9.44: a chase camera 1.5 m up is .159 here, 12 m away 1.27
H = ".159"
CAR = [
    ("statue, car 12 m away", "statue:0:1.27:%s:0,.05,.80:72" % H), ("statue, 30 m away", "statue:-24:3.18:%s:0,.05,.85:52" % H),
    ("statue, 5 m away, looking up", "statue:12:.62:%s:0,.12,.85:88" % H), ("walk 0.2 s, 12 m", "walk@0.2:18:1.27:%s:0,.05,.70:72" % H),
    ("stomp 0.87 s, 12 m", "stomp@0.87:-14:1.27:%s:0,.10,.66:74" % H), ("gun_aim, 25 m", "gun_aim@0:-8:2.65:%s:0,.10,.95:50" % H),
    ("stagger 0.3 s, chest and forearm_r gone, 14 m", "stagger@0.3:-22:1.5:%s:0,.05,.80:66:hide=chest,forearm_r" % H), ("legs off: crawl 0.5 s, 10 m", "crawl@0.5:12:1.45:%s:0,.35,.36:56:%s" % (H, NOLEGS))]


def make(kind, sheet, shot, js, out):
    if kind == "main":
        sheet([s for _, s in MAIN], [n for n, _ in MAIN], 5, out / "big_earl.png", 400, 460)
    else:
        sheet([s for _, s in CAR], [n for n, _ in CAR], 2, out / "big_earl_car.png", 960, 540)
