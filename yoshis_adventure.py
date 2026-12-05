"""
╔══════════════════════════════════════════════════╗
║          🐾  YOSHI'S ADVENTURE  🐾               ║
║   A Celeste / Super Mario style platformer       ║
║   Starring: Yoshi the Dog!                       ║
║   Final Boss: Officer Barksworth, Animal Control ║
╚══════════════════════════════════════════════════╝

Controls:
  Arrow Keys / WASD  : Move
  Z / Space / Up     : Jump (hold for higher, press again for double-jump)
  X / J              : Bark Attack (fires bone projectile)
  C / Shift          : Dash (invincible burst)
  Enter              : Confirm / Continue
  ESC                : Pause
  R (while paused)   : Restart Level
"""

import pygame, sys, math, random, os

pygame.init()
pygame.mixer.init(frequency=44100, size=-16, channels=2, buffer=1024)

# ══════════════════════════════════════════════════════════════
#  GLOBALS
# ══════════════════════════════════════════════════════════════
W, H   = 1280, 720
FPS    = 60
TILE   = 40
GRAVITY_DEFAULT = 0.58

screen = pygame.display.set_mode((W, H))
pygame.display.set_caption("🐾 Yoshi's Adventure")
clock  = pygame.time.Clock()

# ── Colors ────────────────────────────────────────────────────
C = {
    "black":      (  0,   0,   0),
    "white":      (255, 255, 255),
    "cream":      (255, 248, 220),
    "bone":       (240, 230, 180),
    "tan":        (245, 220, 160),
    "brown":      (139,  90,  43),
    "lbrown":     (205, 163, 100),
    "dirt":       (180, 120,  60),
    "bark":       (100,  60,  20),
    "grass":      ( 80, 200,  80),
    "dkgrass":    ( 30, 110,  40),
    "ltgrass":    (140, 220, 100),
    "leaf":       ( 40, 160,  40),
    "sky":        (135, 206, 235),
    "dkblue":     ( 30,  80, 160),
    "steel":      ( 70, 130, 180),
    "ice":        (180, 220, 255),
    "night":      ( 10,  10,  40),
    "moon":       (240, 240, 220),
    "red":        (220,  50,  50),
    "dkred":      (140,  20,  20),
    "orange":     (255, 140,   0),
    "yellow":     (255, 220,   0),
    "gold":       (255, 195,   0),
    "pink":       (255, 150, 180),
    "purple":     (150,  50, 200),
    "gray":       (150, 150, 150),
    "dkgray":     ( 70,  70,  70),
    "ltgray":     (210, 210, 210),
    "green":      ( 60, 180,  75),
    "dkgreen":    ( 20,  90,  35),
    "fire1":      (255,  50,   0),
    "fire2":      (255, 140,   0),
    "fire3":      (255, 230,   0),
    "toxic":      ( 80, 200,  50),
    "toxicdark":  ( 30, 100,  20),
    "shadow":     ( 30,  20,  50),
    "sunset1":    (255, 100,  50),
    "sunset2":    (180,  60, 120),
    "cave":       ( 40,  30,  60),
    "dkcave":     ( 20,  15,  35),
    "pound_wall": ( 90,  80,  70),
}

def lerp(a, b, t):
    return a + (b - a) * t

def lerpC(c1, c2, t):
    t = max(0.0, min(1.0, t))
    return tuple(int(c1[i] + (c2[i] - c1[i]) * t) for i in range(3))

# ══════════════════════════════════════════════════════════════
#  SOUND ENGINE  (numpy-based tone generation)
# ══════════════════════════════════════════════════════════════
try:
    import numpy as np
    SR = 44100

    def _tone(freq, dur, vol=0.3, shape='sine', fade=True):
        t  = np.linspace(0, dur, int(SR * dur), False)
        if shape == 'sine':   w = np.sin(2*np.pi*freq*t)
        elif shape == 'square': w = np.sign(np.sin(2*np.pi*freq*t))
        elif shape == 'saw':  w = 2*(t*freq - np.floor(t*freq+0.5))
        elif shape == 'tri':  w = 2*np.abs(2*(t*freq - np.floor(t*freq+0.5))) - 1
        else:                 w = np.sin(2*np.pi*freq*t)
        if fade:
            fl = max(1, int(SR*min(0.04, dur*0.25)))
            w[:fl]  *= np.linspace(0,1,fl)
            w[-fl:] *= np.linspace(1,0,fl)
        w = (np.clip(w*vol, -1, 1)*32767).astype(np.int16)
        return pygame.sndarray.make_sound(np.column_stack([w,w]))

    def _chord(freqs, dur, vol=0.2, shape='sine'):
        SR2 = 44100
        t   = np.linspace(0, dur, int(SR2*dur), False)
        w   = sum(np.sin(2*np.pi*f*t) for f in freqs)
        w   = w / len(freqs)
        fl  = max(1, int(SR2*0.04))
        w[:fl]  *= np.linspace(0,1,fl)
        w[-fl:] *= np.linspace(1,0,fl)
        w = (np.clip(w*vol, -1, 1)*32767).astype(np.int16)
        return pygame.sndarray.make_sound(np.column_stack([w,w]))

    SFX = {
        "jump":    _tone(380, 0.14, 0.4, 'sine'),
        "djump":   _chord([480,600,760], 0.16, 0.35),
        "land":    _tone(180, 0.10, 0.35, 'square'),
        "bark":    _tone(340, 0.18, 0.45, 'saw'),
        "hit":     _tone(160, 0.18, 0.40, 'square'),
        "coin":    _chord([880,1100,1320], 0.14, 0.38),
        "hurt":    _tone(130, 0.28, 0.50, 'saw'),
        "dash":    _chord([550,700], 0.10, 0.35),
        "death":   _tone(80,  0.50, 0.50, 'saw'),
        "win":     _chord([528,660,792,1056], 0.45, 0.45),
        "stomp":   _chord([200,300], 0.12, 0.40, 'square'),
        "checkpoint": _chord([440,550,660,880], 0.30, 0.40),
        "powerup": _chord([330,440,550,660,880], 0.35, 0.40),
        "boss_hit":_chord([200,250,160], 0.20, 0.45, 'square'),
        "boss_roar":_chord([80,100,60], 0.40, 0.50, 'saw'),
        "alert":   _tone(700, 0.12, 0.30, 'square'),
    }
    SOUNDS_OK = True
except Exception as e:
    SOUNDS_OK = False
    class _FS:
        def play(self): pass
    SFX = {k: _FS() for k in ["jump","djump","land","bark","hit","coin","hurt","dash",
                                "death","win","stomp","checkpoint","powerup","boss_hit",
                                "boss_roar","alert"]}

def sfx(name):
    try:
        SFX[name].play()
    except:
        pass

# ══════════════════════════════════════════════════════════════
#  FONTS
# ══════════════════════════════════════════════════════════════
def _font(sz, bold=False):
    for f in ["Fredoka One","Comic Sans MS","Arial Rounded MT Bold","Trebuchet MS","Arial"]:
        try:
            return pygame.font.SysFont(f, sz, bold=bold)
        except:
            pass
    return pygame.font.Font(None, sz)

F = {
    "title":  _font(90, True),
    "big":    _font(54, True),
    "med":    _font(34, True),
    "small":  _font(24, True),
    "tiny":   _font(17),
    "hud":    _font(22, True),
}

def txt(surf, text, font_key, color, x, y, anchor="topleft", shadow=True, shadow_col=C["black"]):
    fo = F[font_key]
    rendered = fo.render(str(text), True, color)
    r = rendered.get_rect(**{anchor: (x,y)})
    if shadow:
        sh = fo.render(str(text), True, shadow_col)
        surf.blit(sh, (r.x+2, r.y+2))
    surf.blit(rendered, r)
    return r

# ══════════════════════════════════════════════════════════════
#  PARTICLES
# ══════════════════════════════════════════════════════════════
_particles = []

class Particle:
    __slots__ = ("x","y","vx","vy","color","size","life","maxlife","grav","spin","angle")
    def __init__(self, x, y, color, vx=None, vy=None, size=5, life=0.9, grav=0.12, spin=False):
        self.x = float(x); self.y = float(y)
        self.color = color
        self.vx = vx if vx is not None else random.uniform(-3.5, 3.5)
        self.vy = vy if vy is not None else random.uniform(-5.5, -0.5)
        self.size = float(size)
        self.life = life; self.maxlife = life
        self.grav = grav
        self.spin = spin
        self.angle = random.uniform(0, 360)

    def update(self):
        self.x   += self.vx;  self.y += self.vy
        self.vy  += self.grav; self.vx *= 0.96
        self.life -= 1/FPS
        if self.spin: self.angle += self.vx * 3
        return self.life > 0

    def draw(self, surf, cx, cy):
        a = max(0.0, self.life / self.maxlife)
        s = max(1, int(self.size * a))
        px = int(self.x - cx);  py = int(self.y - cy)
        if -20 < px < W+20 and -20 < py < H+20:
            pygame.draw.circle(surf, self.color, (px, py), s)

def emit(x, y, color, n=8, **kw):
    for _ in range(n):
        _particles.append(Particle(x, y, color, **kw))

def emit_burst(x, y, colors, n=12, **kw):
    for _ in range(n):
        _particles.append(Particle(x, y, random.choice(colors), **kw))

def draw_particles(surf, cx, cy):
    global _particles
    _particles = [p for p in _particles if p.update()]
    for p in _particles:
        p.draw(surf, cx, cy)

# ══════════════════════════════════════════════════════════════
#  TILE TYPES + RENDERING
# ══════════════════════════════════════════════════════════════
T_EMPTY    = 0
T_GRASS    = 1
T_DIRT     = 2
T_STONE    = 3
T_ICE      = 4
T_SPIKE    = 5
T_PLATFORM = 6   # one-way
T_BONE     = 7   # bone block
T_FIRE     = 8
T_WATER    = 9
T_KENNEL   = 10  # level exit
T_FENCE    = 11
T_TOXIC    = 12
T_METAL    = 13  # pound walls
T_CONVEYOR_R = 14
T_CONVEYOR_L = 15
T_CRATE    = 16
T_LAVA     = 17
T_CLOUD    = 18  # cloud platform
T_CAGE     = 19  # decorative
T_CHECKPOINT = 20

SOLID  = {T_GRASS,T_DIRT,T_STONE,T_ICE,T_BONE,T_METAL,T_CRATE,T_FENCE}
HAZARD = {T_SPIKE,T_FIRE,T_TOXIC,T_LAVA}
ONEWAY = {T_PLATFORM,T_CLOUD}
SLIPPERY = {T_ICE}

_tile_cache = {}

def draw_tile(surf, tile, sx, sy, frame=0, tx=0, ty_coord=0):
    """Draw a single tile at screen position (sx,sy)."""
    if tile == T_EMPTY: return
    r = pygame.Rect(sx, sy, TILE, TILE)

    if tile == T_GRASS:
        pygame.draw.rect(surf, C["dirt"], r)
        pygame.draw.rect(surf, C["grass"], (sx, sy, TILE, 10))
        for gx in range(3, TILE-3, 6):
            h = 4 if (tx + gx) % 5 < 3 else 2
            pygame.draw.line(surf, C["dkgrass"], (sx+gx, sy+10), (sx+gx-1, sy+10-h), 1)
        pygame.draw.line(surf, C["lbrown"], (sx, sy+14), (sx+TILE, sy+14), 1)
        pygame.draw.line(surf, C["lbrown"], (sx, sy+26), (sx+TILE, sy+26), 1)

    elif tile == T_DIRT:
        pygame.draw.rect(surf, C["dirt"], r)
        pygame.draw.line(surf, C["lbrown"], (sx, sy+13), (sx+TILE, sy+13), 1)
        pygame.draw.line(surf, C["lbrown"], (sx, sy+27), (sx+TILE, sy+27), 1)

    elif tile == T_STONE:
        pygame.draw.rect(surf, C["dkgray"], r)
        pygame.draw.rect(surf, C["gray"],   (sx+1, sy+1, TILE-2, TILE-2))
        pygame.draw.line(surf, C["dkgray"], (sx, sy+TILE//2), (sx+TILE, sy+TILE//2), 2)
        pygame.draw.line(surf, C["dkgray"], (sx+TILE//2, sy), (sx+TILE//2, sy+TILE//2), 2)
        pygame.draw.line(surf, C["dkgray"], (sx, sy+TILE//2+1), (sx+TILE//2, sy+TILE//2+1), 2)

    elif tile == T_ICE:
        pygame.draw.rect(surf, C["ice"], r)
        pygame.draw.rect(surf, (220,245,255), (sx+1, sy+1, TILE-2, TILE-2), 1, border_radius=2)
        pygame.draw.rect(surf, C["white"], (sx+4, sy+4, 8, 3))
        pygame.draw.rect(surf, C["white"], (sx+4, sy+4, 3, 8))

    elif tile == T_SPIKE:
        pygame.draw.rect(surf, C["dkgray"], (sx, sy+TILE-7, TILE, 7))
        for i in range(4):
            bx = sx + 4 + i*9
            pts = [(bx, sy+TILE-7),(bx+5, sy+TILE-7),(bx+2, sy+4)]
            pygame.draw.polygon(surf, C["ltgray"], pts)
            pygame.draw.polygon(surf, C["white"],  pts, 1)

    elif tile == T_PLATFORM:
        pygame.draw.rect(surf, C["brown"], (sx, sy, TILE, 12))
        pygame.draw.rect(surf, C["lbrown"],(sx+2, sy+2, TILE-4, 6))
        pygame.draw.rect(surf, C["bark"],  (sx, sy+11, TILE, 2))

    elif tile == T_BONE:
        pygame.draw.rect(surf, C["bone"], r)
        pygame.draw.rect(surf, C["cream"],(sx+1,sy+1,TILE-2,TILE-2), 1, border_radius=3)
        for bx in [sx+9, sx+29]:
            pygame.draw.circle(surf, C["white"], (bx, sy+8),  6)
            pygame.draw.circle(surf, C["white"], (bx, sy+32), 6)
            pygame.draw.rect(surf, C["white"], (bx-3, sy+8, 6, 24))

    elif tile == T_FIRE:
        t2 = frame*0.1
        base_h = 8
        pygame.draw.rect(surf, C["dkgray"], (sx, sy+TILE-base_h, TILE, base_h))
        for i in range(5):
            fx = sx+4+i*7
            fh = 12 + int(math.sin(t2+i*1.3)*7)
            pygame.draw.rect(surf, C["fire3"], (fx-2, sy+TILE-fh-base_h, 5, fh))
            pygame.draw.rect(surf, C["fire2"], (fx-1, sy+TILE-fh-base_h+4, 3, fh-4))
            pygame.draw.rect(surf, C["fire1"], (fx,   sy+TILE-fh-base_h+8, 1, fh-8))

    elif tile == T_WATER:
        pygame.draw.rect(surf, (30,60,160), r)
        wave = int(math.sin(frame*0.1 + sx*0.04)*3)
        pygame.draw.rect(surf, (50,100,210), (sx, sy+wave, TILE, 8))

    elif tile == T_KENNEL:
        pygame.draw.rect(surf, C["brown"], r)
        pygame.draw.rect(surf, C["dkgreen"],(sx, sy, TILE, 10))
        pts = [(sx,sy+10),(sx+TILE,sy+10),(sx+TILE//2,sy)]
        pygame.draw.polygon(surf, C["dkgreen"], pts)
        pygame.draw.ellipse(surf, C["black"],(sx+8, sy+14, 24, 22))
        pygame.draw.rect(surf, C["lbrown"],(sx+2, sy+2, TILE-4, 6))
        # glowing door pulse
        glow = int(abs(math.sin(frame*0.06))*80+80)
        gs = pygame.Surface((24,22), pygame.SRCALPHA)
        gs.fill((255,220,100,glow))
        surf.blit(gs, (sx+8, sy+14))

    elif tile == T_FENCE:
        pygame.draw.rect(surf, C["dkgray"], r)
        for i in range(3):
            pygame.draw.rect(surf, C["gray"], (sx+1+i*13, sy+1, 11, TILE-2), border_radius=2)
        pygame.draw.rect(surf, C["ltgray"],(sx, sy+4, TILE, 4))
        pygame.draw.rect(surf, C["ltgray"],(sx, sy+TILE-8, TILE, 4))

    elif tile == T_TOXIC:
        pygame.draw.rect(surf, C["toxicdark"], r)
        bub = int(math.sin(frame*0.08+sx*0.1)*3)
        pygame.draw.rect(surf, C["toxic"],(sx, sy+bub, TILE, 10))
        for bx in [sx+8, sx+22, sx+35]:
            by2 = sy+12+int(math.sin(frame*0.1+bx)*5)
            pygame.draw.circle(surf, C["toxic"],(bx, by2), 4)

    elif tile == T_METAL:
        pygame.draw.rect(surf, (70,80,90), r)
        pygame.draw.rect(surf, (100,115,130),(sx+2,sy+2,TILE-4,TILE-4), 1, border_radius=2)
        for i in range(0,TILE,8):
            pygame.draw.line(surf, (90,105,118),(sx,sy+i),(sx+TILE,sy+i),1)
        pygame.draw.circle(surf, C["dkgray"],(sx+5,sy+5),3)
        pygame.draw.circle(surf, C["dkgray"],(sx+TILE-5,sy+5),3)
        pygame.draw.circle(surf, C["dkgray"],(sx+5,sy+TILE-5),3)
        pygame.draw.circle(surf, C["dkgray"],(sx+TILE-5,sy+TILE-5),3)

    elif tile == T_CONVEYOR_R or tile == T_CONVEYOR_L:
        pygame.draw.rect(surf, (60,50,40), r)
        offset = (frame * (2 if tile==T_CONVEYOR_R else -2)) % TILE
        for i in range(-TILE, TILE*2, 10):
            xx = sx + (i + offset) % TILE
            pygame.draw.line(surf, C["lbrown"],(xx, sy+4),(xx, sy+TILE-4), 2)
        pygame.draw.rect(surf, C["brown"],(sx, sy, TILE, 5))
        pygame.draw.rect(surf, C["brown"],(sx, sy+TILE-5, TILE, 5))
        arrow = ">" if tile==T_CONVEYOR_R else "<"
        at = F["tiny"].render(arrow, True, C["yellow"])
        surf.blit(at, (sx+TILE//2-4, sy+TILE//2-7))

    elif tile == T_CRATE:
        pygame.draw.rect(surf, C["lbrown"], r)
        pygame.draw.rect(surf, C["brown"],  r, 3, border_radius=3)
        pygame.draw.line(surf, C["brown"],(sx, sy),(sx+TILE, sy+TILE), 2)
        pygame.draw.line(surf, C["brown"],(sx+TILE, sy),(sx, sy+TILE), 2)

    elif tile == T_LAVA:
        t2 = frame*0.07
        pygame.draw.rect(surf, (180,30,0), r)
        for i in range(5):
            lx = sx+4+i*7
            lh = 8+int(math.sin(t2+i*0.8)*5)
            pygame.draw.rect(surf, C["fire2"],(lx-2,sy+TILE-lh,5,lh))
        pygame.draw.rect(surf, C["fire1"],(sx, sy, TILE, 4))

    elif tile == T_CLOUD:
        pygame.draw.rect(surf, (255,255,255,200),(sx,sy,TILE,14), border_radius=6)
        pygame.draw.ellipse(surf, (240,240,255),(sx-4,sy-8,TILE+8,22))

    elif tile == T_CHECKPOINT:
        # Flag pole
        pygame.draw.rect(surf, C["gray"],(sx+TILE//2-2, sy, 4, TILE))
        col = C["green"] if True else C["dkgray"]  # will be toggled by game
        pygame.draw.rect(surf, col,(sx+TILE//2+2, sy+4, 16, 12))
        pygame.draw.line(surf, C["yellow"],(sx+TILE//2, sy),(sx+TILE//2, sy+TILE),2)


# ══════════════════════════════════════════════════════════════
#  BACKGROUND RENDERER
# ══════════════════════════════════════════════════════════════
def draw_bg(surf, world, cam_x, cam_y, frame):
    worlds = {
        1: {"top":(135,206,235), "bot":(200,240,200)},  # Park
        2: {"top":(150,180,230), "bot":(160,220,160)},  # Neighborhood
        3: {"top":( 80,160, 90), "bot":( 40,100, 50)},  # Dog Park (arena)
        4: {"top":(  8,  8, 35), "bot":( 20, 30, 70)},  # Night Alley
        5: {"top":( 50, 10, 10), "bot":(100, 25, 25)},  # The Pound
        6: {"top":( 20, 60,120), "bot":( 10, 30, 80)},  # Underground Sewers
        7: {"top":(200,100, 50), "bot":(150, 50, 20)},  # Sunset Rooftops
        8: {"top":( 50, 10, 60), "bot":( 10,  5, 30)},  # Final Lair
    }
    info = worlds.get(world, worlds[1])
    top, bot = info["top"], info["bot"]

    # Gradient sky
    for y in range(H):
        pygame.draw.line(surf, lerpC(top, bot, y/H), (0,y), (W,y))

    # World-specific parallax layers
    if world == 4 or world == 8:  # Night / Final Lair
        # Stars
        random.seed(42)
        for _ in range(100):
            sx2 = (random.randint(0,4000) - cam_x*0.08) % (W+100)
            sy2 = random.randint(0, H//2+50)
            blink = abs(math.sin(frame*0.04 + random.random()*10))
            sc = lerpC((100,100,150),(230,230,255), blink)
            pygame.draw.circle(surf, sc, (int(sx2), int(sy2)), 1)

        # Moon
        mx = (1200 - cam_x*0.04) % (W+200) - 100
        pygame.draw.circle(surf, C["moon"], (int(mx),70), 44)
        pygame.draw.circle(surf, lerpC(C["night"],C["moon"],0.2), (int(mx)+14,62), 32)

        # City silhouette
        random.seed(11)
        for i in range(20):
            bx = (random.randint(0,5000) - cam_x*0.18) % (W+120) - 60
            bh = random.randint(80, 220)
            bw = random.randint(30, 70)
            pygame.draw.rect(surf, (15,15,30), (int(bx),H-bh,bw,bh))
            # Windows
            for wy in range(H-bh+8, H-10, 14):
                for wx in range(int(bx)+5, int(bx)+bw-5, 10):
                    lit = random.random() < 0.4
                    wc  = C["yellow"] if lit else (20,20,40)
                    pygame.draw.rect(surf, wc,(wx,wy,6,8))

    elif world == 7:  # Sunset Rooftops
        # Sunset gradient overlay
        sg = pygame.Surface((W,H), pygame.SRCALPHA)
        for y in range(H):
            alpha = int(80*(1-y/H))
            pygame.draw.line(sg, (*C["sunset1"][:3], alpha), (0,y),(W,y))
        surf.blit(sg,(0,0))

        # Distant city
        random.seed(33)
        for i in range(15):
            bx = (random.randint(0,4000)-cam_x*0.12)%(W+100)-50
            bh = random.randint(60,180)
            bw = random.randint(40,90)
            col = lerpC(C["sunset2"],(60,40,80),0.5)
            pygame.draw.rect(surf, col, (int(bx),H-bh,bw,bh))

    elif world == 5:  # The Pound
        # Searchlight
        sa = frame * 1.2
        sl_x = int(W//2 + math.cos(math.radians(sa))*300)
        sl_y = -20
        sl_surf = pygame.Surface((W,H), pygame.SRCALPHA)
        pygame.draw.polygon(sl_surf, (255,255,200,18),
            [(sl_x,sl_y),(sl_x-80,H),(sl_x+80,H)])
        surf.blit(sl_surf,(0,0))

    else:  # Day worlds
        # Clouds
        random.seed(77)
        for i in range(14):
            cx2 = (random.randint(0,5000)-cam_x*0.28)%(W+220)-110
            cy2 = random.randint(20, H//3)
            cw  = random.randint(90,200)
            for j in range(3):
                pygame.draw.ellipse(surf,(245,248,255,220) if j<2 else (235,240,255,200),
                    (int(cx2)+j*32, cy2+j*8, cw-j*20, 36-j*6))

        # Mountains
        random.seed(55)
        for i in range(9):
            mx2 = (random.randint(0,4000)-cam_x*0.13)%(W+320)-160
            mh  = random.randint(100,260)
            mc  = lerpC((90,120,80),(60,100,60), random.random())
            pygame.draw.polygon(surf, mc, [(int(mx2),H),(int(mx2)+160,H-mh),(int(mx2)+320,H)])
            # Snow
            pygame.draw.polygon(surf,(235,242,255),
                [(int(mx2)+115,H-mh+25),(int(mx2)+160,H-mh),(int(mx2)+205,H-mh+25)])

        # Trees (foreground parallax)
        random.seed(22)
        for i in range(24):
            tx2 = (random.randint(0,6000)-cam_x*0.55)%(W+120)-60
            th  = random.randint(55,115)
            ty2 = H - th
            pygame.draw.rect(surf, C["bark"],(int(tx2)-5, ty2+th//2, 10, th//2))
            pygame.draw.circle(surf,C["dkgreen"],(int(tx2),ty2+30),28)
            pygame.draw.circle(surf,C["leaf"],   (int(tx2)-12,ty2+42),18)
            pygame.draw.circle(surf,C["leaf"],   (int(tx2)+12,ty2+42),18)
            pygame.draw.circle(surf,C["ltgrass"],(int(tx2),ty2+16),14)


# ══════════════════════════════════════════════════════════════
#  SCREEN EFFECTS
# ══════════════════════════════════════════════════════════════
class ScreenFX:
    def __init__(self):
        self.flash_a = 0
        self.flash_c = C["white"]
        self.shake_t = 0
        self.shake_str = 0
        self.vignette = 0.0  # 0 = none, 1 = full

    def flash(self, color=None, strength=160):
        self.flash_c = color or C["white"]
        self.flash_a = strength

    def shake(self, frames=8, strength=6):
        self.shake_t   = frames
        self.shake_str = strength

    def get_offset(self):
        if self.shake_t > 0:
            s = self.shake_str * (self.shake_t / 10)
            return (random.randint(-int(s),int(s)), random.randint(-int(s),int(s)))
        return (0, 0)

    def update_draw(self, surf, frame):
        if self.shake_t > 0: self.shake_t -= 1
        if self.flash_a > 0:
            fl = pygame.Surface((W,H), pygame.SRCALPHA)
            fl.fill((*self.flash_c, int(self.flash_a)))
            surf.blit(fl,(0,0))
            self.flash_a = max(0, self.flash_a - 9)
        if self.vignette > 0:
            vig = pygame.Surface((W,H), pygame.SRCALPHA)
            for band in range(80):
                alpha = int(self.vignette * band * 2.5)
                pygame.draw.rect(vig,(0,0,0,min(255,alpha)),(band,band,W-band*2,H-band*2), 2)
            surf.blit(vig,(0,0))

SFX_OBJ = ScreenFX()


# ══════════════════════════════════════════════════════════════
#  DOG CHARACTER SPRITE
# ══════════════════════════════════════════════════════════════
def draw_dog(surf, x, y, facing, state, frame, size=1.0, hit_flash=False):
    """Animated Yoshi dog sprite – golden retriever style."""
    W2 = int(38*size); H2 = int(44*size)
    spr = pygame.Surface((W2+24, H2+20), pygame.SRCALPHA)
    cx = (W2+24)//2; cy = (H2+20)-4

    # Colors
    body  = (210,165,100)
    dark  = (165,110, 55)
    belly = (248,225,168)
    nose  = ( 45, 25, 15)
    eye_c = (  0,  0,  0)
    ear_c = (175,120, 65)
    tail_c= (228,185,110)
    tongue= (225, 75, 95)
    collar= (220, 50, 50)  # Yoshi's red collar

    if hit_flash:
        body=belly=dark=ear_c=tail_c=(255,120,120)

    bounce = int(math.sin(frame*0.38)*2.5*size) if state=='run' else 0
    leg_sw = int(math.sin(frame*0.38)*7*size)   if state=='run' else 0

    # ── Tail ──────────────────────────────────────
    tw = math.sin(frame*0.25)*35
    tx = cx + int(16*size)
    ty = cy - int(22*size) + bounce
    tail_pts = [
        (tx + int(math.cos(math.radians(tw))*12),
         ty + int(math.sin(math.radians(tw))*14)),
        (tx + int(math.cos(math.radians(tw))*22),
         ty + int(math.sin(math.radians(tw))*4)),
        (tx + int(math.cos(math.radians(tw))*18),
         ty + int(math.sin(math.radians(tw))*22)),
    ]
    pygame.draw.polygon(spr, tail_c, tail_pts)
    pygame.draw.polygon(spr, dark, tail_pts, 1)

    # ── Body ──────────────────────────────────────
    pygame.draw.ellipse(spr, body,  (cx-W2//2,   cy-H2//2+bounce, W2, H2))
    pygame.draw.ellipse(spr, belly, (cx-int(13*size), cy-int(8*size)+bounce,
                                      int(26*size),   int(25*size)))

    # ── Collar ────────────────────────────────────
    pygame.draw.rect(spr, collar, (cx-int(11*size), cy-int(28*size)+bounce,
                                   int(22*size), int(5*size)), border_radius=2)
    # Collar tag
    pygame.draw.circle(spr, C["gold"], (cx, cy-int(24*size)+bounce), int(3*size))

    # ── Ears ──────────────────────────────────────
    for ex in [-1, 1]:
        ep = pygame.Rect(cx + ex*int(10*size) - int(7*size),
                         cy - int(H2*0.7) + bounce,
                         int(13*size), int(18*size))
        pygame.draw.ellipse(spr, ear_c, ep)
        # inner ear
        iep = pygame.Rect(ep.x+int(2*size), ep.y+int(3*size),
                          ep.width-int(4*size), ep.height-int(6*size))
        pygame.draw.ellipse(spr, lerpC(ear_c, belly, 0.4), iep)

    # ── Head ──────────────────────────────────────
    hx = cx - int(16*size); hy = cy - int(H2*0.75) + bounce
    hw = int(32*size);       hh = int(28*size)
    pygame.draw.ellipse(spr, body, (hx, hy, hw, hh))

    # ── Snout ──────────────────────────────────────
    snout_r = pygame.Rect(cx-int(11*size), cy-int(14*size)+bounce,
                           int(22*size),   int(16*size))
    pygame.draw.ellipse(spr, belly, snout_r)

    # ── Nose ──────────────────────────────────────
    pygame.draw.ellipse(spr, nose,
        (cx-int(6*size), cy-int(19*size)+bounce, int(12*size), int(8*size)))
    # Nose shine
    pygame.draw.circle(spr, (90,60,45),
        (cx-int(3*size), cy-int(18*size)+bounce), int(2*size))

    # ── Eyes ──────────────────────────────────────
    eye_offset = int(8*size)
    eye_y = cy - int(21*size) + bounce
    for ex2 in [-eye_offset, eye_offset]:
        pygame.draw.circle(spr, eye_c,   (cx+ex2, eye_y),  int(4.5*size))
        pygame.draw.circle(spr, (50,30,10),(cx+ex2, eye_y), int(3*size))
        pygame.draw.circle(spr, C["white"],(cx+ex2+int(1.5*size), eye_y-int(2*size)), int(1.5*size))

    # Eyebrows (expression)
    if state == 'hurt':
        for ex2 in [-eye_offset, eye_offset]:
            pygame.draw.line(spr, dark,
                (cx+ex2-int(4*size), eye_y-int(7*size)),
                (cx+ex2+int(4*size), eye_y-int(4*size)), int(1.5*size))
    elif state in ('attack','dash'):
        for ex2 in [-eye_offset, eye_offset]:
            pygame.draw.line(spr, dark,
                (cx+ex2-int(4*size), eye_y-int(6*size)),
                (cx+ex2+int(4*size), eye_y-int(8*size)), int(1.5*size))

    # ── Tongue ──────────────────────────────────────
    if state in ('idle','attack') and (frame//20)%2==0:
        pygame.draw.ellipse(spr, tongue,
            (cx-int(5*size), cy-int(5*size)+bounce, int(10*size), int(8*size)))

    # ── Legs ──────────────────────────────────────
    for i, (lx2, swing) in enumerate([(-int(13*size), -leg_sw),
                                       ( int(5*size),   leg_sw)]):
        ly2 = cy - int(10*size) + bounce
        pygame.draw.ellipse(spr, dark, (cx+lx2, ly2+swing, int(10*size), int(16*size)))
        # Paw
        pygame.draw.ellipse(spr, belly, (cx+lx2-int(2*size),
                                          ly2+swing+int(13*size),
                                          int(14*size), int(7*size)))

    # ── Dash trail ──────────────────────────────────
    if state == 'dash':
        for i in range(4):
            alpha = 60-i*12
            trail = spr.copy(); trail.set_alpha(alpha)
            offset_x = (i+1)*10*(1 if facing==1 else -1)
            surf.blit(trail, (x-(W2+24)//2-offset_x, y-(H2+20)+4))

    # Flip for facing direction
    final = pygame.transform.flip(spr, True, False) if facing==-1 else spr
    surf.blit(final, (x-(W2+24)//2, y-(H2+20)+4))


# ══════════════════════════════════════════════════════════════
#  PROJECTILE
# ══════════════════════════════════════════════════════════════
class Proj:
    def __init__(self, x, y, vx, vy, color, size=6, dmg=1, owner='enemy', gravity=0.08, life=4.0):
        self.x=float(x); self.y=float(y)
        self.vx=float(vx); self.vy=float(vy)
        self.color=color; self.size=size; self.dmg=dmg
        self.owner=owner; self.grav=gravity
        self.life=life; self.alive=True
        self.frame=0
        self.angle=math.degrees(math.atan2(vy, vx))

    @property
    def rect(self):
        return pygame.Rect(self.x-self.size, self.y-self.size, self.size*2, self.size*2)

    def update(self, tiles, rows, cols):
        self.x += self.vx; self.y += self.vy
        self.vy += self.grav; self.frame += 1
        self.life -= 1/FPS
        # Tile collision
        tx = int(self.x//TILE); ty = int(self.y//TILE)
        if 0<=ty<rows and 0<=tx<cols and tiles[ty][tx] in SOLID:
            self.alive = False
        if self.x<-100 or self.x>(cols+2)*TILE or self.y>(rows+2)*TILE or self.life<=0:
            self.alive = False

    def draw(self, surf, cx, cy):
        px=int(self.x-cx); py=int(self.y-cy)
        if -30<px<W+30 and -30<py<H+30:
            s = self.size
            pygame.draw.circle(surf, self.color, (px,py), s)
            # Trail
            pygame.draw.circle(surf, lerpC(self.color,C["white"],0.6),
                (int(self.x-self.vx*1.8-cx), int(self.y-self.vy*1.8-cy)), max(1,s//2))
            # Shine
            pygame.draw.circle(surf, C["white"], (px-s//3, py-s//3), max(1,s//3))


# ══════════════════════════════════════════════════════════════
#  MOVING PLATFORM
# ══════════════════════════════════════════════════════════════
class MovingPlatform:
    def __init__(self, x, y, w, color, path_type='h', amplitude=80, speed=1.2):
        self.x = float(x); self.y = float(y)
        self.ox = float(x); self.oy = float(y)
        self.w = w; self.h = 12
        self.color = color
        self.path = path_type  # 'h' or 'v' or 'circle'
        self.amp   = amplitude
        self.speed = speed
        self.t     = random.uniform(0, math.pi*2)
        self.vx = 0.0; self.vy = 0.0  # for player riding

    @property
    def rect(self):
        return pygame.Rect(int(self.x), int(self.y), self.w, self.h)

    def update(self):
        old_x = self.x; old_y = self.y
        self.t += self.speed * 0.02
        if self.path == 'h':
            self.x = self.ox + math.cos(self.t) * self.amp
        elif self.path == 'v':
            self.y = self.oy + math.sin(self.t) * self.amp
        elif self.path == 'circle':
            self.x = self.ox + math.cos(self.t) * self.amp
            self.y = self.oy + math.sin(self.t) * self.amp * 0.5
        self.vx = self.x - old_x
        self.vy = self.y - old_y

    def draw(self, surf, cx, cy):
        sx = int(self.x-cx); sy = int(self.y-cy)
        pygame.draw.rect(surf, self.color, (sx, sy, self.w, self.h), border_radius=4)
        pygame.draw.rect(surf, lerpC(self.color, C["white"],0.3), (sx+2, sy+2, self.w-4, 5))
        pygame.draw.rect(surf, lerpC(self.color, C["black"],0.3), (sx,sy,self.w,self.h), 1, border_radius=4)


# ══════════════════════════════════════════════════════════════
#  COIN / COLLECTIBLE
# ══════════════════════════════════════════════════════════════
class Coin:
    def __init__(self, x, y, kind='bone'):
        self.x=x; self.y=y
        self.kind=kind  # 'bone', 'big_bone', 'heart', 'star'
        self.bob = random.uniform(0, math.pi*2)
        self.alive = True
        self.collect_anim = 0

    @property
    def rect(self):
        return pygame.Rect(self.x-14, self.y-14, 28, 28)

    def update(self):
        self.bob += 0.07
        if not self.alive:
            self.collect_anim += 1

    def draw(self, surf, cx, cy):
        if not self.alive and self.collect_anim > 20: return
        bx = int(self.x-cx)
        by = int(self.y-cy + math.sin(self.bob)*5)
        alpha = 255 if self.alive else max(0, 255 - self.collect_anim*15)

        temp = pygame.Surface((32,32), pygame.SRCALPHA)
        tc = 16; ty2 = 16

        if self.kind == 'bone' or self.kind == 'big_bone':
            sc = 1.4 if self.kind=='big_bone' else 1.0
            g = C["gold"] if self.kind=='big_bone' else C["bone"]
            # Horizontal bone
            for end_x in [-int(6*sc), int(6*sc)]:
                pygame.draw.circle(temp, g, (tc+end_x, ty2-int(3*sc)), int(4*sc))
                pygame.draw.circle(temp, g, (tc+end_x, ty2+int(3*sc)), int(4*sc))
            pygame.draw.rect(temp, g, (tc-int(6*sc)+1, ty2-int(2*sc),
                                        int(12*sc), int(4*sc)))

        elif self.kind == 'heart':
            pygame.draw.circle(temp, C["red"], (tc-4, ty2-2), 5)
            pygame.draw.circle(temp, C["red"], (tc+4, ty2-2), 5)
            pts = [(tc-9,ty2-2),(tc,ty2+8),(tc+9,ty2-2)]
            pygame.draw.polygon(temp, C["red"], pts)
            pygame.draw.circle(temp, C["pink"],(tc-3,ty2-4),2)

        elif self.kind == 'star':
            pts = []
            for i in range(5):
                a = math.radians(i*72-90)
                pts.append((tc+int(math.cos(a)*11), ty2+int(math.sin(a)*11)))
                a2 = math.radians(i*72+36-90)
                pts.append((tc+int(math.cos(a2)*5), ty2+int(math.sin(a2)*5)))
            pygame.draw.polygon(temp, C["yellow"], pts)
            pygame.draw.polygon(temp, C["gold"],   pts, 1)

        temp.set_alpha(alpha)
        surf.blit(temp, (bx-16, by-16))


# ══════════════════════════════════════════════════════════════
#  CHECKPOINT
# ══════════════════════════════════════════════════════════════
class Checkpoint:
    def __init__(self, x, y):
        self.x=x; self.y=y
        self.activated=False
        self.anim=0

    @property
    def rect(self):
        return pygame.Rect(self.x, self.y-TILE*2, TILE, TILE*2)

    def update(self):
        if self.activated: self.anim += 1

    def draw(self, surf, cx, cy):
        sx=int(self.x-cx); sy=int(self.y-cy)
        # Flag pole
        pygame.draw.rect(surf, C["gray"],(sx+18, sy-TILE*2, 4, TILE*2))
        col = C["green"] if self.activated else C["dkgray"]
        flag_w = 20 + int(math.sin(self.anim*0.15)*4)
        pygame.draw.rect(surf, col,(sx+22, sy-TILE*2+4, flag_w, 14), border_radius=2)
        if self.activated:
            # Sparkles
            if self.anim % 8 == 0:
                emit(self.x+20+cx, self.y-TILE*1.5+cy, C["gold"], n=3, vy=-2, size=3)


# ══════════════════════════════════════════════════════════════
#  ENEMY AI
# ══════════════════════════════════════════════════════════════
class Enemy:
    TYPES = {
        "squirrel": dict(hp=2, speed=1.4, atk_cd=100, atk_range=260, patrol_range=120,
                         color=(150,150,150), score=100, w=30, h=36),
        "cat":      dict(hp=3, speed=2.0, atk_cd=75,  atk_range=280, patrol_range=140,
                         color=(220,180,100), score=150, w=30, h=38),
        "mailman":  dict(hp=3, speed=1.7, atk_cd=65,  atk_range=320, patrol_range=160,
                         color=(60,80,160), score=150, w=32, h=44),
        "raccoon":  dict(hp=4, speed=1.6, atk_cd=90,  atk_range=200, patrol_range=100,
                         color=(90,90,90), score=200, w=34, h=38),
        "dogcatcher": dict(hp=5, speed=2.2, atk_cd=55, atk_range=360, patrol_range=200,
                           color=(60,60,120), score=300, w=36, h=48),
        "rat":      dict(hp=2, speed=2.4, atk_cd=120, atk_range=180, patrol_range=80,
                         color=(100,80,80), score=80, w=24, h=28),
        "big_cat":  dict(hp=5, speed=1.8, atk_cd=60,  atk_range=300, patrol_range=160,
                         color=(180,120,60), score=250, w=40, h=46),
    }

    def __init__(self, etype, x, y, patrol_left=None, patrol_right=None):
        d = self.TYPES.get(etype, self.TYPES["squirrel"])
        self.etype=etype; self.x=float(x); self.y=float(y)
        self.vx=0.0; self.vy=0.0
        self.hp=d["hp"]; self.max_hp=d["hp"]
        self.speed=d["speed"]; self.atk_cd=d["atk_cd"]
        self.atk_range=d["atk_range"]; self.patrol_range=d["patrol_range"]
        self.color=d["color"]; self.score=d["score"]
        self.w=d["w"]; self.h=d["h"]
        self.pat_l = patrol_left  if patrol_left  is not None else x-self.patrol_range
        self.pat_r = patrol_right if patrol_right is not None else x+self.patrol_range
        self.facing = -1
        self.alert = False; self.alert_t=0
        self.atk_t = 0; self.stun_t=0
        self.alive=True; self.die_t=0
        self.projs = []
        self.frame=0
        self.on_ground=False
        self.jump_t = 0

    @property
    def rect(self):
        return pygame.Rect(self.x-self.w//2, self.y-self.h, self.w, self.h)

    def update(self, tiles, rows, cols, player, grav):
        if not self.alive:
            self.die_t += 1
            return

        self.frame += 1
        if self.stun_t > 0:
            self.stun_t -= 1
            self.vx *= 0.78
        else:
            dx  = player.x - self.x
            dist= abs(dx)

            # Alert system
            if dist < self.atk_range:
                if not self.alert:
                    sfx("alert"); emit(self.x, self.y-self.h-10, C["red"], n=3, vy=-3, size=4)
                self.alert=True; self.alert_t=90
            if self.alert_t>0: self.alert_t -= 1
            else: self.alert = False

            # Movement
            if self.alert:
                spd = self.speed * (1.4 if self.hp<=1 else 1.0)
                self.vx = spd * (1 if dx>0 else -1)
                # Jump over obstacles
                if self.on_ground and self.jump_t<=0:
                    # Check wall ahead
                    nx = int((self.x + self.vx*5) // TILE)
                    ty2 = int((self.y-1) // TILE)
                    if 0<=ty2<rows and 0<=nx<cols and tiles[ty2][nx] in SOLID:
                        self.vy = -12; self.jump_t = 40
                self.jump_t = max(0, self.jump_t-1)
            else:
                # Patrol
                if   self.x <= self.pat_l: self.vx =  abs(self.speed)*0.7
                elif self.x >= self.pat_r: self.vx = -abs(self.speed)*0.7
            self.facing = 1 if self.vx>=0 else -1

            # Attack
            self.atk_t -= 1
            if self.atk_t<=0 and dist<self.atk_range and self.alert:
                self._attack(player)
                self.atk_t = self.TYPES[self.etype]["atk_cd"]

        # Physics
        self.vy = min(self.vy+grav, 16)
        self.x += self.vx
        self._res_x(tiles,rows,cols)
        self.y += self.vy
        self.on_ground = False
        self._res_y(tiles,rows,cols)

        # Update projectiles
        self.projs = [p for p in self.projs if p.alive]
        for p in self.projs: p.update(tiles,rows,cols)

    def _attack(self, player):
        dx=player.x-self.x; dy=(player.y-20)-self.y
        dist=math.hypot(dx,dy) or 1

        if self.etype == 'squirrel':
            self.projs.append(Proj(self.x, self.y-20,
                dx/dist*5.5, dy/dist*4-1, C["brown"], 5, 1))

        elif self.etype == 'cat':
            for a in [-0.4, 0, 0.4]:
                self.projs.append(Proj(self.x, self.y-22,
                    dx/dist*4.5+a*2, dy/dist*3.5-0.5, (255,170,60), 4, 1))

        elif self.etype == 'mailman':
            self.projs.append(Proj(self.x, self.y-30,
                dx/dist*7, dy/dist*3.5-2, C["white"], 7, 1, gravity=0.04))

        elif self.etype == 'raccoon':
            for a in [-1, 1]:
                self.projs.append(Proj(self.x, self.y-22,
                    dx/dist*5+a, dy/dist*4-1, (100,80,180), 6, 1))

        elif self.etype == 'dogcatcher':
            # Throws a net (big, slow)
            self.projs.append(Proj(self.x, self.y-35,
                dx/dist*6, dy/dist*2-3, (80,200,80), 10, 1, gravity=0.15))

        elif self.etype == 'rat':
            self.projs.append(Proj(self.x, self.y-15,
                dx/dist*6.5, dy/dist*4-0.5, (120,90,90), 4, 1))

        elif self.etype == 'big_cat':
            for a in [-0.6, -0.2, 0.2, 0.6]:
                self.projs.append(Proj(self.x, self.y-25,
                    dx/dist*5+a*2, dy/dist*4, (220,130,50), 5, 1))

    def _res_x(self, tiles, rows, cols):
        hw = self.w//2
        for ty2 in [int((self.y-self.h+2)//TILE), int((self.y-2)//TILE)]:
            if not 0<=ty2<rows: continue
            for sign, tx2 in [(1,int((self.x+hw)//TILE)),(-1,int((self.x-hw-1)//TILE))]:
                if 0<=tx2<cols and tiles[ty2][tx2] in SOLID:
                    if sign==1 and self.vx>0:
                        self.x=tx2*TILE-hw; self.vx=-self.vx*0.3
                    elif sign==-1 and self.vx<0:
                        self.x=(tx2+1)*TILE+hw; self.vx=-self.vx*0.3

    def _res_y(self, tiles, rows, cols):
        hw = self.w//2-2
        if self.vy>0:
            ty2=int(self.y//TILE)
            if 0<=ty2<rows:
                for tx2 in [int((self.x-hw)//TILE), int((self.x+hw)//TILE)]:
                    if 0<=tx2<cols and tiles[ty2][tx2] in SOLID:
                        self.y=ty2*TILE; self.vy=0; self.on_ground=True
        elif self.vy<0:
            ty2=int((self.y-self.h)//TILE)
            if 0<=ty2<rows:
                for tx2 in [int((self.x-hw)//TILE), int((self.x+hw)//TILE)]:
                    if 0<=tx2<cols and tiles[ty2][tx2] in SOLID:
                        self.y=(ty2+1)*TILE+self.h; self.vy=0

    def hit(self, dmg=1):
        if self.stun_t>0: return False
        self.hp -= dmg; self.stun_t = 25
        emit(self.x, self.y-20, C["red"], n=10, size=5)
        sfx("hit")
        if self.hp<=0:
            self.alive=False
            emit(self.x, self.y-20, C["gold"], n=18, size=7, vy=-4)
            emit(self.x, self.y-20, C["yellow"], n=8, size=4, vy=-3)
            sfx("stomp")
            return True
        return False

    def draw(self, surf, cx, cy, frame):
        if not self.alive:
            if self.die_t>30: return
            alpha = max(0, 255-self.die_t*9)
        else:
            alpha = 255

        sx=int(self.x-cx); sy=int(self.y-cy)
        spr = pygame.Surface((self.w+30, self.h+20), pygame.SRCALPHA)
        ec = self.w//2+15; ec_y = self.h+15
        bounce = int(math.sin(frame*0.3)*2) if self.alive else 0
        col = self.color

        if self.etype == 'squirrel':
            # Grey squirrel
            pygame.draw.ellipse(spr, col, (ec-11, ec_y-34+bounce, 22, 34))
            pygame.draw.ellipse(spr, lerpC(col,C["white"],0.4), (ec-7, ec_y-24+bounce, 14, 18))
            # Bushy tail
            t_pts = [(ec+9,ec_y-22+bounce),(ec+26,ec_y-40+bounce),
                     (ec+32,ec_y-18+bounce),(ec+18,ec_y-4+bounce)]
            pygame.draw.polygon(spr, lerpC(col,(80,60,30),0.3), t_pts)
            # Head
            pygame.draw.ellipse(spr, col, (ec-10,ec_y-46+bounce,20,18))
            # Ears
            for exo in [-8,8]:
                pygame.draw.polygon(spr, col,
                    [(ec+exo,ec_y-45+bounce),(ec+exo-3,ec_y-56+bounce),(ec+exo+3,ec_y-48+bounce)])
            # Eyes
            pygame.draw.circle(spr, C["black"],(ec-4,ec_y-38+bounce),2)
            pygame.draw.circle(spr, C["black"],(ec+4,ec_y-38+bounce),2)
            # Cheeks
            pygame.draw.circle(spr, (200,150,150),(ec-6,ec_y-34+bounce),3)
            pygame.draw.circle(spr, (200,150,150),(ec+6,ec_y-34+bounce),3)

        elif self.etype == 'cat' or self.etype == 'big_cat':
            sc = 1.3 if self.etype=='big_cat' else 1.0
            pygame.draw.ellipse(spr, col,
                (ec-int(13*sc),ec_y-int(36*sc)+bounce,int(26*sc),int(36*sc)))
            pygame.draw.ellipse(spr, lerpC(col,C["white"],0.35),
                (ec-int(9*sc),ec_y-int(26*sc)+bounce,int(18*sc),int(22*sc)))
            # Head
            pygame.draw.ellipse(spr, col,
                (ec-int(13*sc),ec_y-int(50*sc)+bounce,int(26*sc),int(20*sc)))
            # Cat ears
            for exo in [-1,1]:
                pygame.draw.polygon(spr, col,[
                    (ec+exo*int(13*sc), ec_y-int(46*sc)+bounce),
                    (ec+exo*int(17*sc), ec_y-int(57*sc)+bounce),
                    (ec+exo*int(5*sc),  ec_y-int(48*sc)+bounce)])
            # Eyes (angry slit)
            for exo in [-5,5]:
                pygame.draw.ellipse(spr, (60,40,10),
                    (ec+int(exo*sc)-int(3*sc), ec_y-int(44*sc)+bounce, int(6*sc),int(5*sc)))
                pygame.draw.line(spr, C["black"],
                    (ec+int(exo*sc), ec_y-int(46*sc)+bounce),
                    (ec+int(exo*sc), ec_y-int(41*sc)+bounce), int(1.5*sc))
            # Whiskers
            for wy in range(3):
                pygame.draw.line(spr,(180,180,180),
                    (ec-int(14*sc), ec_y-int(36*sc)+bounce+wy*2),
                    (ec,            ec_y-int(36*sc)+bounce+wy*2), 1)
                pygame.draw.line(spr,(180,180,180),
                    (ec, ec_y-int(36*sc)+bounce+wy*2),
                    (ec+int(14*sc), ec_y-int(36*sc)+bounce+wy*2), 1)

        elif self.etype == 'mailman':
            # Blue uniform
            pygame.draw.ellipse(spr, col, (ec-14, ec_y-44+bounce, 28, 44))
            # Belt
            pygame.draw.rect(spr, C["black"],(ec-14, ec_y-20+bounce, 28, 5))
            pygame.draw.rect(spr, C["gold"],(ec-4, ec_y-20+bounce, 8, 5))
            # Head
            pygame.draw.ellipse(spr, (230,195,155),(ec-10, ec_y-58+bounce, 20, 18))
            # Hat
            pygame.draw.rect(spr, (40,40,100),(ec-14, ec_y-68+bounce, 28, 10), border_radius=2)
            pygame.draw.rect(spr, (50,50,120),(ec-18, ec_y-60+bounce, 36, 5))
            # Mail bag
            pygame.draw.rect(spr, C["yellow"],(ec+8, ec_y-30+bounce, 14, 16), border_radius=2)
            pygame.draw.line(spr, C["dkgray"],(ec+10,ec_y-30+bounce),(ec+20,ec_y-30+bounce),1)
            # Eyes angry
            pygame.draw.circle(spr, C["black"],(ec-3,ec_y-52+bounce),2)
            pygame.draw.circle(spr, C["black"],(ec+3,ec_y-52+bounce),2)
            pygame.draw.line(spr, C["black"],(ec-7,ec_y-56+bounce),(ec-1,ec_y-55+bounce),2)
            pygame.draw.line(spr, C["black"],(ec+1,ec_y-55+bounce),(ec+7,ec_y-56+bounce),2)

        elif self.etype == 'raccoon':
            pygame.draw.ellipse(spr, col, (ec-13, ec_y-36+bounce, 26, 36))
            pygame.draw.ellipse(spr, C["white"],(ec-8, ec_y-28+bounce, 16, 20))
            # Mask
            pygame.draw.ellipse(spr, col, (ec-11,ec_y-48+bounce, 22, 16))
            pygame.draw.ellipse(spr, C["black"],(ec-9, ec_y-46+bounce, 6,  7))
            pygame.draw.ellipse(spr, C["black"],(ec+3, ec_y-46+bounce, 6,  7))
            pygame.draw.circle(spr, C["black"],(ec, ec_y-44+bounce), 2)  # nose
            # Ears
            for exo in [-8,8]:
                pygame.draw.circle(spr, col, (ec+exo, ec_y-52+bounce), 5)
                pygame.draw.circle(spr, C["white"],(ec+exo, ec_y-52+bounce), 2)
            # Striped tail
            for ts in range(5):
                tc2 = col if ts%2==0 else C["black"]
                pygame.draw.ellipse(spr, tc2, (ec+12+ts*3, ec_y-20+bounce, 8, 25-ts*2))

        elif self.etype == 'dogcatcher':
            # Full uniform + helmet
            pygame.draw.ellipse(spr, col, (ec-15, ec_y-48+bounce, 30, 48))
            pygame.draw.rect(spr, C["black"],(ec-15,ec_y-22+bounce,30,5))
            pygame.draw.ellipse(spr, (210,180,140),(ec-11, ec_y-62+bounce, 22, 18))
            # Safety helmet
            pygame.draw.ellipse(spr, C["yellow"],(ec-13, ec_y-70+bounce, 26, 16))
            pygame.draw.rect(spr, C["yellow"],(ec-15, ec_y-60+bounce, 30, 4))
            # Net
            pygame.draw.line(spr, C["dkgray"],(ec, ec_y-40+bounce),(ec+20, ec_y-55+bounce), 3)
            pygame.draw.circle(spr, (80,200,80),(ec+20,ec_y-55+bounce),13,2)
            # Badge
            pygame.draw.circle(spr, C["gold"],(ec+10,ec_y-40+bounce),5)
            # Eyes behind visor
            pygame.draw.rect(spr, (100,200,100),(ec-10, ec_y-61+bounce, 20, 8), border_radius=3)

        elif self.etype == 'rat':
            pygame.draw.ellipse(spr, col, (ec-10, ec_y-26+bounce, 20, 26))
            pygame.draw.ellipse(spr, lerpC(col,C["pink"],0.3),(ec-7, ec_y-20+bounce, 14, 14))
            pygame.draw.ellipse(spr, col, (ec-9, ec_y-36+bounce, 18, 14))
            pygame.draw.circle(spr, C["black"],(ec-3,ec_y-31+bounce),2)
            pygame.draw.circle(spr, C["black"],(ec+3,ec_y-31+bounce),2)
            # Big ears
            for exo in [-6,6]:
                pygame.draw.circle(spr, col, (ec+exo, ec_y-38+bounce), 5)
                pygame.draw.circle(spr, C["pink"],(ec+exo, ec_y-38+bounce), 3)
            # Long tail
            pygame.draw.arc(spr, (80,60,60),
                pygame.Rect(ec+5, ec_y-10+bounce, 18, 18), 0, math.pi, 2)

        if self.facing == -1:
            spr = pygame.transform.flip(spr, True, False)
        spr.set_alpha(alpha)
        surf.blit(spr, (sx - (self.w+30)//2, sy - (self.h+20)))

        # HP bar (only for enemies with >1 max_hp and when alerted)
        if self.alive and self.max_hp > 2 and self.alert:
            bw=38; bh=5
            bx2=sx-bw//2; by2=sy-self.h-14
            pygame.draw.rect(surf, C["dkred"],(bx2,by2,bw,bh))
            pygame.draw.rect(surf, C["green"],(bx2,by2,int(bw*self.hp/self.max_hp),bh))
            pygame.draw.rect(surf, C["black"],(bx2,by2,bw,bh),1)

        # Alert "!" icon
        if self.alive and self.alert_t>0 and self.alert_t<60:
            at2 = F["tiny"].render("!", True, C["red"])
            surf.blit(at2, (sx-4, sy-self.h-26))

        # Projectiles
        for p in self.projs: p.draw(surf, cx, cy)


# ══════════════════════════════════════════════════════════════
#  BOSS BASE + SPECIFIC BOSSES
# ══════════════════════════════════════════════════════════════
class BossBase:
    def __init__(self, x, y):
        self.x=float(x); self.y=float(y)
        self.vx=0.0; self.vy=0.0
        self.facing=-1; self.frame=0
        self.hp=1; self.max_hp=1
        self.phase=1; self.invuln=0
        self.projs=[]; self.alive=True
        self.defeated=False; self.defeat_t=0
        self.state="intro"; self.state_t=200
        self.w=60; self.h=70
        self.on_ground=False
        self.shake_on_hit=True

    @property
    def rect(self):
        return pygame.Rect(self.x-self.w//2, self.y-self.h, self.w, self.h)

    def _physics(self, tiles, rows, cols, grav):
        self.vy = min(self.vy+grav, 18)
        self.x += self.vx
        self.x = max(self.w//2+TILE, min(self.x, cols*TILE-self.w//2-TILE))
        hw = self.w//2
        for ty2 in [int((self.y-self.h+2)//TILE), int((self.y-2)//TILE)]:
            if 0<=ty2<rows:
                for sign, tx2 in [(1,int((self.x+hw)//TILE)),(-1,int((self.x-hw-1)//TILE))]:
                    if 0<=tx2<cols and tiles[ty2][tx2] in SOLID:
                        if sign==1 and self.vx>0:   self.x=tx2*TILE-hw; self.vx=0
                        elif sign==-1 and self.vx<0: self.x=(tx2+1)*TILE+hw; self.vx=0

        self.y += self.vy
        self.on_ground=False
        hw2 = self.w//2-3
        if self.vy>0:
            ty2=int(self.y//TILE)
            if 0<=ty2<rows:
                for tx2 in [int((self.x-hw2)//TILE), int((self.x+hw2)//TILE)]:
                    if 0<=tx2<cols and tiles[ty2][tx2] in SOLID:
                        self.y=ty2*TILE; self.vy=0; self.on_ground=True
        elif self.vy<0:
            ty2=int((self.y-self.h)//TILE)
            if 0<=ty2<rows:
                for tx2 in [int((self.x-hw2)//TILE), int((self.x+hw2)//TILE)]:
                    if 0<=tx2<cols and tiles[ty2][tx2] in SOLID:
                        self.y=(ty2+1)*TILE+self.h; self.vy=0

    def hit(self, dmg=1):
        if self.invuln>0 or self.defeated: return False
        self.hp -= dmg
        self.invuln = 45
        emit(self.x, self.y-self.h//2, C["red"], n=14, size=6)
        emit(self.x, self.y-self.h//2, C["orange"], n=6, size=4)
        sfx("boss_hit")
        if self.hp<=0:
            self.hp=0; self.defeated=True; self.alive=False
            emit_burst(self.x, self.y-self.h//2,
                [C["gold"],C["yellow"],C["orange"],C["white"]], n=50, size=8, vy=-5)
            SFX_OBJ.shake(25, 10)
            SFX_OBJ.flash(C["white"], 200)
            sfx("win")
        else:
            if self.shake_on_hit: SFX_OBJ.shake(8,5)
            SFX_OBJ.flash(C["red"], 50)
        return True

    def _proj_update(self, tiles, rows, cols):
        self.projs = [p for p in self.projs if p.alive]
        for p in self.projs: p.update(tiles, rows, cols)

    def draw_projs(self, surf, cx, cy):
        for p in self.projs: p.draw(surf, cx, cy)

    def draw_hp_bar(self, surf, label, cx, cy):
        if self.defeated: return
        bw=420; bh=18; margin=20
        bx2=W//2-bw//2; by2=H-60
        # Background
        pygame.draw.rect(surf, C["black"],(bx2-4, by2-28, bw+8, bh+36), border_radius=8)
        pygame.draw.rect(surf, C["dkred"],(bx2, by2, bw, bh), border_radius=6)
        hp_r = self.hp/self.max_hp
        hcol = lerpC(C["red"], C["green"], hp_r)
        pygame.draw.rect(surf, hcol, (bx2, by2, int(bw*hp_r), bh), border_radius=6)
        # Phase notch
        if self.max_hp > 4:
            mid = bx2 + bw//2
            pygame.draw.rect(surf, C["yellow"],(mid-1, by2, 2, bh))
        pygame.draw.rect(surf, C["white"],(bx2, by2, bw, bh), 2, border_radius=6)
        txt(surf, label, "hud", C["white"], W//2, by2-20, anchor="center")
        if self.phase==2:
            txt(surf, "⚡ PHASE 2 - ENRAGED!", "tiny", C["orange"], W//2, by2+22, anchor="center")


class BossRex(BossBase):
    """Rex the Bully Bulldog — Level 3 Boss"""
    def __init__(self, x, y):
        super().__init__(x,y)
        self.hp=self.max_hp=6; self.w=68; self.h=72
        self.state="intro"; self.state_t=180
        self.charge_dir=1

    def update(self, tiles, rows, cols, player, grav):
        if self.defeated: self.defeat_t+=1; return
        self.frame+=1
        if self.invuln>0: self.invuln-=1

        if self.phase==1 and self.hp<=3: self.phase=2; sfx("boss_roar")

        dx=player.x-self.x; self.facing=1 if dx>0 else -1
        self.state_t-=1

        if self.state=="intro":
            self.vx*=0.9
            if self.state_t<=0: self.state="idle"; self.state_t=40

        elif self.state=="idle":
            self.vx*=0.85
            if self.state_t<=0:
                roll=random.random()
                spd = 1.3 if self.phase==1 else 1.8
                if abs(dx)<280 and roll<0.40:
                    self.state="charge"; self.state_t=int(50/spd)
                    self.charge_dir=1 if dx>0 else -1
                    sfx("boss_roar")
                elif roll<0.70:
                    self.state="throw"; self.state_t=50
                elif self.on_ground:
                    self.state="jump"; self.vy=-15; self.state_t=80
                else:
                    self.state="walk"; self.state_t=70

        elif self.state=="walk":
            self.vx = (2.5 if self.phase==2 else 1.8)*(1 if dx>0 else -1)
            if self.state_t<=0: self.state="idle"; self.state_t=35; self.vx=0

        elif self.state=="charge":
            spd = 10 if self.phase==2 else 7.5
            self.vx = spd * self.charge_dir
            emit(self.x, self.y, C["dkgray"], n=1, vx=-self.charge_dir*3, vy=-1, size=4)
            if self.state_t<=0:
                self.vx=0; self.state="idle"; self.state_t=55

        elif self.state=="throw":
            if self.state_t==30:
                count = 5 if self.phase==2 else 3
                for i in range(count):
                    ang = math.radians(-70 + i*(140/(count-1)))
                    spd=7+(self.phase-1)*2
                    self.projs.append(Proj(self.x, self.y-50,
                        math.cos(ang)*spd*(1 if dx>0 else -1),
                        math.sin(ang)*spd-1, C["bone"], 9, 1, gravity=0.18))
            if self.state_t<=0: self.state="idle"; self.state_t=55

        elif self.state=="jump":
            if self.on_ground and self.state_t<70:
                # Groundslam on landing
                emit(self.x, self.y, C["dkgray"], n=20, size=6, vy=-3)
                SFX_OBJ.shake(10, 7)
                if self.phase==2:
                    for a in [-5,5]:
                        self.projs.append(Proj(self.x, self.y-5,
                            a, -8, C["brown"], 8, 1, gravity=0.25))
                self.state="idle"; self.state_t=45

        self._physics(tiles,rows,cols,grav)
        self._proj_update(tiles,rows,cols)

    def draw(self, surf, cx, cy):
        if self.defeated and self.defeat_t>100: return
        sx=int(self.x-cx); sy=int(self.y-cy)

        spr=pygame.Surface((self.w+40,self.h+30), pygame.SRCALPHA)
        ec=self.w//2+20; ey=self.h+20

        bounce = int(math.sin(self.frame*0.2)*4) if self.state=='walk' else 0
        col  = (200,110,50) if self.phase==2 else (185,125,65)
        dark = (130,75,25)
        belly= (235,200,150)

        # Giant bulldog body
        pygame.draw.ellipse(spr, col, (ec-28, ey-60+bounce, 56, 60))
        pygame.draw.ellipse(spr, belly,(ec-18, ey-44+bounce, 36, 40))
        # Head (HUGE and flat-faced)
        pygame.draw.ellipse(spr, col, (ec-32, ey-82+bounce, 64, 30))
        # Wrinkles
        for wx in range(-20, 22, 7):
            pygame.draw.line(spr, dark, (ec+wx,ey-78+bounce),(ec+wx,ey-68+bounce), 1)
        # Snout (very flat)
        pygame.draw.ellipse(spr, belly, (ec-20, ey-78+bounce, 40, 24))
        # Massive nose
        pygame.draw.ellipse(spr, C["black"],(ec-10,ey-82+bounce,20,12))
        pygame.draw.circle(spr, (60,40,30),(ec-4,ey-79+bounce),3) # nostril
        pygame.draw.circle(spr, (60,40,30),(ec+4,ey-79+bounce),3)
        # Angry eyes (red-tinged for phase 2)
        eye_col = C["red"] if self.phase==2 else (40,20,10)
        for exo in [-16,16]:
            pygame.draw.circle(spr, C["dkgray"],(ec+exo, ey-86+bounce), 7)
            pygame.draw.circle(spr, eye_col,    (ec+exo, ey-86+bounce), 5)
            pygame.draw.circle(spr, C["white"], (ec+exo-2,ey-88+bounce), 2)
        # Heavy eyebrows (angry)
        for exo in [-16,16]:
            pygame.draw.line(spr, dark,
                (ec+exo-7, ey-94+bounce),(ec+exo+7, ey-90+bounce), 3)
        # Spike collar
        for i in range(10):
            ang = math.radians(i*36)
            spx = ec + int(26*math.cos(ang)); spy = ey-55+bounce+int(12*math.sin(ang))
            pygame.draw.circle(spr, C["dkgray"],(spx,spy),4)
            pygame.draw.polygon(spr, C["gray"],[
                (spx-2,spy-3),(spx+2,spy-3),(spx,spy-8)])
        # Legs
        for lx in [-20,8]:
            pygame.draw.rect(spr, dark, (ec+lx, ey-18+bounce, 14, 24), border_radius=4)
            pygame.draw.ellipse(spr, belly,(ec+lx-3, ey+4+bounce, 20, 8))

        # Charge dust
        if self.state=='charge':
            for i in range(4):
                pygame.draw.circle(spr, C["ltgray"],
                    (ec-self.charge_dir*(22+i*6), ey-6+bounce+i*2), 5-i)

        # Phase 2 fire aura
        if self.phase==2:
            for i in range(6):
                ang = math.radians(self.frame*5+i*60)
                fx2 = ec+int(math.cos(ang)*32); fy2 = ey-35+bounce+int(math.sin(ang)*20)
                pygame.draw.circle(spr, C["fire2"],(fx2,fy2), 5)
                pygame.draw.circle(spr, C["fire3"],(fx2,fy2), 3)

        if self.invuln>0 and self.invuln%6<3:
            spr.set_alpha(80)
        if self.defeated:
            spr = pygame.transform.rotate(spr, min(90, self.defeat_t*2.5))
            spr.set_alpha(max(0, 255-self.defeat_t*3))
        if self.facing==-1:
            spr = pygame.transform.flip(spr, True, False)

        surf.blit(spr, (sx-(self.w+40)//2, sy-(self.h+30)+5))
        self.draw_hp_bar(surf, "🐶 REX — The Bully Bulldog", cx, cy)
        self.draw_projs(surf, cx, cy)


class BossAnimalControl(BossBase):
    """Officer Barksworth — Final Boss, Level 8"""
    def __init__(self, x, y):
        super().__init__(x,y)
        self.hp=self.max_hp=10; self.w=72; self.h=80
        self.state="intro"; self.state_t=240
        self.summoned=0

    def update(self, tiles, rows, cols, player, grav):
        if self.defeated: self.defeat_t+=1; return
        self.frame+=1
        if self.invuln>0: self.invuln-=1
        if self.phase==1 and self.hp<=5:
            self.phase=2; sfx("boss_roar"); SFX_OBJ.flash(C["red"], 150)

        dx=player.x-self.x; self.facing=1 if dx>0 else -1
        self.state_t-=1

        if self.state=="intro":
            self.vx*=0.88
            if self.state_t<=0: self.state="idle"; self.state_t=50

        elif self.state=="idle":
            self.vx*=0.82
            if self.state_t<=0:
                roll=random.random()
                spd_mult=1.5 if self.phase==2 else 1.0
                p2_bonus = 0.25 if self.phase==2 else 0
                if roll < 0.22+p2_bonus:
                    self.state="charge"; self.state_t=int(55/spd_mult)
                elif roll < 0.44+p2_bonus:
                    self.state="net"; self.state_t=55
                elif roll < 0.62:
                    self.state="dart"; self.state_t=45
                elif roll < 0.76:
                    self.state="walk"; self.state_t=80
                elif roll < 0.88 and self.on_ground:
                    self.state="jump"; self.vy=-17; self.state_t=100
                else:
                    self.state="summon"; self.state_t=80

        elif self.state=="walk":
            spd = 3.0 if self.phase==2 else 2.0
            self.vx = spd*(1 if dx>0 else -1)
            if self.state_t<=0: self.state="idle"; self.state_t=40; self.vx=0

        elif self.state=="charge":
            spd = 9.5 if self.phase==2 else 7.0
            self.vx = spd*(1 if dx>0 else -1)
            emit(self.x, self.y, C["dkgray"], n=1, vx=-self.vx*0.15, vy=-1, size=5)
            if self.state_t<=0: self.vx=0; self.state="idle"; self.state_t=55

        elif self.state=="net":
            if self.state_t==35:
                count=4 if self.phase==2 else 3
                for i in range(count):
                    ang = math.radians(-50 + i*(100/(count-1)))
                    spd = 7 if self.phase==2 else 5.5
                    self.projs.append(Proj(self.x, self.y-55,
                        math.cos(ang)*spd*(1 if dx>0 else -1),
                        math.sin(ang)*spd-2, (80,210,80), 11, 1, gravity=0.12))
            if self.state_t<=0: self.state="idle"; self.state_t=50

        elif self.state=="dart":
            if self.state_t==25:
                count=2 if self.phase==2 else 1
                for _ in range(count):
                    spd=10 if self.phase==2 else 8
                    dx2=(player.x-self.x); dy2=(player.y-20-(self.y-50))
                    dist=math.hypot(dx2,dy2) or 1
                    self.projs.append(Proj(self.x, self.y-55,
                        dx2/dist*spd, dy2/dist*spd, C["red"], 6, 2, gravity=0.03))
            if self.state_t<=0: self.state="idle"; self.state_t=45

        elif self.state=="jump":
            if self.on_ground and self.state_t<90:
                emit(self.x, self.y, C["dkgray"], n=25, size=7, vy=-4)
                SFX_OBJ.shake(12, 8)
                # Shockwave projectiles
                for a in [-8,-4,4,8]:
                    self.projs.append(Proj(self.x, self.y-5,
                        a, -5, C["dkred"], 7, 1, gravity=0.20))
                self.state="idle"; self.state_t=50

        elif self.state=="summon":
            if self.state_t==50 and self.summoned < 6:
                # Will be handled by game loop
                self._summon_flag=True; self.summoned+=1
            else:
                self._summon_flag=False
            if self.state_t<=0: self.state="idle"; self.state_t=60

        self._physics(tiles,rows,cols,grav)
        self._proj_update(tiles,rows,cols)

    def draw(self, surf, cx, cy):
        if self.defeated and self.defeat_t>120: return
        sx=int(self.x-cx); sy=int(self.y-cy)
        spr=pygame.Surface((self.w+50, self.h+30), pygame.SRCALPHA)
        ec=self.w//2+25; ey=self.h+20

        bounce = int(math.sin(self.frame*0.18)*3) if self.state=='walk' else 0
        uniform = (80,30,30) if self.phase==2 else (55,55,110)
        skin = (225,190,148)
        hat_c = (35,35,95) if self.phase==1 else (90,20,20)

        # Phase 2: driving capture van
        if self.phase==2:
            van_col=(70,70,200) if self.phase==1 else (160,40,40)
            pygame.draw.rect(spr, (100,40,40),(ec-36,ey-58+bounce,72,48), border_radius=6)
            pygame.draw.rect(spr, (150,60,60),(ec-28,ey-57+bounce,26,18), border_radius=2) # windshield
            pygame.draw.circle(spr, (20,20,20),(ec-22,ey-12+bounce),9)
            pygame.draw.circle(spr, (20,20,20),(ec+22,ey-12+bounce),9)
            pygame.draw.circle(spr, C["dkgray"],(ec-22,ey-12+bounce),5)
            pygame.draw.circle(spr, C["dkgray"],(ec+22,ey-12+bounce),5)
            # "ANIMAL CONTROL" text on side
            at3 = F["tiny"].render("ANIMAL CONTROL", True, C["yellow"])
            spr.blit(at3, (ec-at3.get_width()//2, ey-42+bounce))
            # Lights flashing
            if self.frame%12<6:
                pygame.draw.circle(spr, C["red"],   (ec-20, ey-62+bounce), 5)
                pygame.draw.circle(spr, C["yellow"],(ec+20, ey-62+bounce), 5)
            else:
                pygame.draw.circle(spr, C["yellow"],(ec-20, ey-62+bounce), 5)
                pygame.draw.circle(spr, C["red"],   (ec+20, ey-62+bounce), 5)
            # Officer sticking out top
            pygame.draw.ellipse(spr, skin, (ec-9, ey-76+bounce, 18, 16))
            pygame.draw.rect(spr, hat_c, (ec-13, ey-84+bounce, 26, 10), border_radius=2)
        else:
            # Full officer uniform
            pygame.draw.ellipse(spr, uniform, (ec-22, ey-62+bounce, 44, 62))
            pygame.draw.rect(spr, C["black"],(ec-22, ey-28+bounce, 44, 7))
            pygame.draw.rect(spr, C["gold"], (ec-5,  ey-28+bounce, 10, 7))
            # Shoulder pads
            for exo in [-22,22]:
                pygame.draw.rect(spr, lerpC(uniform,C["black"],0.3),
                    (ec+exo-4, ey-60+bounce, 10, 14), border_radius=2)
            # Head
            pygame.draw.ellipse(spr, skin, (ec-13, ey-78+bounce, 26, 22))
            # Official hat
            pygame.draw.rect(spr, hat_c, (ec-18, ey-90+bounce, 36, 14), border_radius=2)
            pygame.draw.rect(spr, lerpC(hat_c,C["white"],0.2),(ec-22,ey-78+bounce,44,6))
            # Badge
            pygame.draw.circle(spr, C["gold"],(ec+12, ey-52+bounce), 7)
            pygame.draw.circle(spr, C["yellow"],(ec+12,ey-52+bounce), 5)
            txt_b = F["tiny"].render("AC", True, C["dkgray"])
            spr.blit(txt_b, (ec+8, ey-56+bounce))
            # Eyes
            pygame.draw.circle(spr, C["black"],(ec-5, ey-70+bounce),3)
            pygame.draw.circle(spr, C["black"],(ec+5, ey-70+bounce),3)
            pygame.draw.line(spr, C["black"],(ec-9,ey-75+bounce),(ec-1,ey-73+bounce), 2)
            pygame.draw.line(spr, C["black"],(ec+1,ey-73+bounce),(ec+9,ey-75+bounce), 2)
            # Capture net (weapon)
            net_dir = 1 if self.facing==1 else -1
            pygame.draw.line(spr, C["dkgray"],(ec, ey-48+bounce),(ec+net_dir*28, ey-65+bounce), 3)
            pygame.draw.circle(spr, (80,210,80),(ec+net_dir*28, ey-65+bounce), 16, 2)
            for ni in range(4):
                pygame.draw.line(spr, (60,180,60),
                    (ec+net_dir*20+ni*net_dir*3, ey-65+bounce),
                    (ec+net_dir*18+ni*net_dir*3, ey-52+bounce), 1)

        # Attack indicators
        if self.state=='net':
            at3=F["small"].render("NET!", True, (80,255,80))
            spr.blit(at3,(ec-at3.get_width()//2, ey-100+bounce))
        elif self.state=='dart':
            at3=F["small"].render("DART!", True, C["red"])
            spr.blit(at3,(ec-at3.get_width()//2, ey-100+bounce))
        elif self.state=='summon':
            at3=F["small"].render("BACKUP!", True, C["yellow"])
            spr.blit(at3,(ec-at3.get_width()//2, ey-100+bounce))

        if self.invuln>0 and self.invuln%6<3:
            spr.set_alpha(80)
        if self.defeated:
            spr=pygame.transform.rotate(spr, min(90, self.defeat_t*2))
            spr.set_alpha(max(0, 255-self.defeat_t*2))
        if self.facing==-1:
            spr=pygame.transform.flip(spr, True, False)

        surf.blit(spr, (sx-(self.w+50)//2, sy-(self.h+30)+5))
        self.draw_hp_bar(surf, "🚐 OFFICER BARKSWORTH — Animal Control", cx, cy)
        self.draw_projs(surf, cx, cy)


# ══════════════════════════════════════════════════════════════
#  LEVEL DESIGN (8 levels)
# ══════════════════════════════════════════════════════════════
def _flat_ground(m, row_start, row_end, col_start, col_end, top_tile=T_GRASS, fill=T_DIRT):
    for x in range(col_start, col_end):
        m[row_start][x] = top_tile
        for y in range(row_start+1, row_end):
            m[y][x] = fill

def _platform(m, row, col_start, col_end, tile=T_GRASS):
    for x in range(col_start, col_end):
        m[row][x] = tile

def _stone_col(m, col, row_start, row_end, tile=T_STONE):
    for y in range(row_start, row_end):
        m[y][col] = tile

def make_level(idx):
    builders = [
        _build_l1, _build_l2, _build_l3, _build_l4,
        _build_l5, _build_l6, _build_l7, _build_l8
    ]
    return builders[idx]()

def _base(rows, cols):
    return [[T_EMPTY]*cols for _ in range(rows)]

# ─────────────────────────────────────────────────────────────
def _build_l1():
    R,C2 = 20, 60
    m = _base(R,C2)
    _flat_ground(m, 16,R, 0,C2)
    # Starter platforms
    _platform(m,13,4,9)
    _platform(m,11,12,17)
    _platform(m,9, 20,25)
    _platform(m,12,28,33)
    _platform(m,10,36,41)
    _platform(m,8, 44,50, T_BONE)
    _platform(m,13,53,58)
    # Kennel
    m[15][57] = T_KENNEL; m[16][57]=T_EMPTY
    # Coins
    coins=[]
    for x in range(4,9):   coins.append((x*TILE+TILE//2, 12*TILE, 'bone'))
    for x in range(12,17): coins.append((x*TILE+TILE//2, 10*TILE, 'bone'))
    for x in range(20,25): coins.append((x*TILE+TILE//2,  8*TILE, 'bone'))
    for x in range(44,50): coins.append((x*TILE+TILE//2,  7*TILE, 'big_bone'))
    coins.append((29*TILE, 11*TILE, 'star'))
    # Checkpoints
    checkpoints = [(21*TILE, 16*TILE)]
    # Moving platforms
    mplatforms=[
        dict(x=30*TILE,y=14*TILE,w=TILE*3,color=C["lbrown"],path='h',amp=70,spd=1.0),
    ]
    enemies=[
        dict(type='squirrel',x=10*TILE,y=15*TILE,pl=7*TILE,pr=13*TILE),
        dict(type='squirrel',x=24*TILE,y=15*TILE,pl=20*TILE,pr=28*TILE),
        dict(type='cat',     x=36*TILE,y=15*TILE,pl=33*TILE,pr=40*TILE),
    ]
    return dict(map=m,rows=R,cols=C2,coins=coins,checkpoints=checkpoints,
        enemies=enemies,mplatforms=mplatforms,boss=None,
        world=1, name="Level 1: The Park",
        story=["Yoshi woke up to find ALL the neighborhood bones had been STOLEN!",
               "The evil Officer Barksworth of Animal Control scattered them across the city.",
               "Yoshi must journey across town, defeat his lackeys, and reclaim the GOLDEN BONE!",
               "CONTROLS:  ←→ Move   |   Z/Space: Jump (double-jump available!)",
               "X: Bark Attack  |  C/Shift: Dash  |  Stomp enemies by jumping on them!"],
        player_start=(2*TILE, 15*TILE), gravity=GRAVITY_DEFAULT)

def _build_l2():
    R,C2 = 22, 68
    m = _base(R,C2)
    _flat_ground(m,18,R,0,C2)
    # Platforms
    _platform(m,15,3,8)
    _platform(m,13,11,16, T_STONE)
    _platform(m,11,19,24)
    _platform(m,9, 27,32, T_BONE)
    _platform(m,12,35,40)
    _platform(m,10,43,48, T_STONE)
    _platform(m,8, 51,56, T_GRASS)
    _platform(m,13,59,65, T_GRASS)
    # Pits
    for x in range(8,11):
        for y in range(18,R): m[y][x]=T_EMPTY
    for x in range(32,35):
        for y in range(18,R): m[y][x]=T_EMPTY
    for x in range(56,59):
        for y in range(18,R): m[y][x]=T_EMPTY
    # Spikes in pit
    for x in range(8,11):   m[17][x]=T_SPIKE
    for x in range(32,35):  m[17][x]=T_SPIKE
    # Kennel
    m[17][66] = T_KENNEL; m[18][66]=T_EMPTY
    coins=[]
    for x in range(3,8):    coins.append((x*TILE+TILE//2, 14*TILE, 'bone'))
    for x in range(19,24):  coins.append((x*TILE+TILE//2, 10*TILE, 'bone'))
    for x in range(27,32):  coins.append((x*TILE+TILE//2,  8*TILE, 'big_bone'))
    for x in range(51,56):  coins.append((x*TILE+TILE//2,  7*TILE, 'bone'))
    coins.append((42*TILE, 9*TILE, 'heart'))
    coins.append((63*TILE, 12*TILE, 'star'))
    checkpoints=[(25*TILE,18*TILE),(50*TILE,18*TILE)]
    mplatforms=[
        dict(x=36*TILE,y=16*TILE,w=TILE*3,color=C["brown"],path='v',amp=50,spd=1.2),
        dict(x=62*TILE,y=16*TILE,w=TILE*3,color=C["lbrown"],path='h',amp=60,spd=0.9),
    ]
    enemies=[
        dict(type='squirrel',x=5*TILE,y=17*TILE,pl=3*TILE,pr=7*TILE),
        dict(type='cat',     x=14*TILE,y=17*TILE,pl=11*TILE,pr=16*TILE),
        dict(type='mailman', x=22*TILE,y=17*TILE,pl=18*TILE,pr=26*TILE),
        dict(type='raccoon', x=38*TILE,y=17*TILE,pl=35*TILE,pr=42*TILE),
        dict(type='squirrel',x=53*TILE,y=17*TILE,pl=51*TILE,pr=55*TILE),
        dict(type='mailman', x=62*TILE,y=12*TILE,pl=59*TILE,pr=64*TILE),
    ]
    return dict(map=m,rows=R,cols=C2,coins=coins,checkpoints=checkpoints,
        enemies=enemies,mplatforms=mplatforms,boss=None,
        world=1, name="Level 2: The Neighborhood",
        story=["The neighborhood streets are crawling with enemies.",
               "Beware the Mailman — he hurls letters like ninja stars!",
               "Raccoons have moved in and they are NOT happy to see Yoshi.",
               "Watch for the pits! A double-jump might save your life."],
        player_start=(2*TILE,17*TILE), gravity=GRAVITY_DEFAULT)

def _build_l3():
    """Boss level: Rex the Bully Bulldog"""
    R,C2 = 22, 52
    m = _base(R,C2)
    _flat_ground(m,18,R,0,C2, T_STONE, T_STONE)
    # Arena walls
    for y in range(5,19):
        m[y][0]=T_STONE; m[y][1]=T_STONE
        m[y][50]=T_STONE; m[y][51]=T_STONE
    # Platforms in arena
    _platform(m,14,5,13, T_BONE)
    _platform(m,11,21,29, T_BONE)
    _platform(m,14,38,46, T_BONE)
    _platform(m,8,14,18, T_STONE)
    _platform(m,8,32,38, T_STONE)
    _platform(m,6,22,28, T_STONE)
    coins=[]
    for x in range(5,13):  coins.append((x*TILE+TILE//2,13*TILE,'bone'))
    for x in range(21,29): coins.append((x*TILE+TILE//2,10*TILE,'big_bone'))
    for x in range(38,46): coins.append((x*TILE+TILE//2,13*TILE,'bone'))
    coins.append((24*TILE, 5*TILE, 'star'))
    checkpoints=[(3*TILE,18*TILE)]
    enemies=[
        dict(type='squirrel',x=9*TILE,y=17*TILE,pl=5*TILE,pr=13*TILE),
        dict(type='cat',     x=42*TILE,y=17*TILE,pl=38*TILE,pr=46*TILE),
    ]
    boss=dict(type='rex', x=40*TILE, y=17*TILE)
    return dict(map=m,rows=R,cols=C2,coins=coins,checkpoints=checkpoints,
        enemies=enemies,mplatforms=[],boss=boss,
        world=3, name="Level 3: Dog Park — REX THE BULLY",
        story=["The Dog Park... once a place of joy and fetch.",
               "Rex, the enormous bulldog, has CLAIMED it as his turf.",
               "He can CHARGE across the arena and THROW bones!",
               "When enraged (Phase 2), he gets faster and throws MORE bones!",
               "Jump on his head or Bark at him to deal damage. Hit him 6 times!"],
        player_start=(4*TILE,17*TILE), gravity=GRAVITY_DEFAULT)

def _build_l4():
    """Midnight Alley — ice, fire, fast cats"""
    R,C2 = 22, 70
    m = _base(R,C2)
    _flat_ground(m,18,R,0,C2, T_STONE, T_STONE)
    # Night theme, ice and fire mix
    _platform(m,15,2,8, T_ICE)
    _platform(m,13,11,16, T_ICE)
    _platform(m,11,19,24, T_STONE)
    _platform(m,9, 27,33, T_ICE)
    _platform(m,7, 36,42, T_STONE)
    _platform(m,11,45,50, T_ICE)
    _platform(m,9, 53,58, T_STONE)
    _platform(m,13,61,67, T_ICE)
    # Walls/ceiling
    for y in range(4,19): m[y][0]=T_STONE; m[y][C2-1]=T_STONE
    # Fire traps
    for x in range(8,11):   m[17][x]=T_FIRE
    for x in range(43,46):  m[17][x]=T_FIRE
    for x in range(58,61):  m[17][x]=T_FIRE
    # Spikes
    for x in range(24,27):  m[17][x]=T_SPIKE
    # Pits
    for x in range(16,19):
        for y in range(18,R): m[y][x]=T_EMPTY
    # Kennel
    m[12][67]=T_KENNEL; m[13][67]=T_EMPTY
    coins=[]
    for x in range(2,8):   coins.append((x*TILE+TILE//2,14*TILE,'bone'))
    for x in range(27,33): coins.append((x*TILE+TILE//2, 8*TILE,'big_bone'))
    for x in range(61,67): coins.append((x*TILE+TILE//2,12*TILE,'bone'))
    coins.append((38*TILE, 6*TILE,'star'))
    coins.append((40*TILE,10*TILE,'heart'))
    checkpoints=[(20*TILE,18*TILE),(50*TILE,18*TILE)]
    mplatforms=[
        dict(x=29*TILE,y=15*TILE,w=TILE*3,color=C["steel"],path='h',amp=80,spd=1.5),
        dict(x=55*TILE,y=15*TILE,w=TILE*3,color=C["ice"],path='v',amp=55,spd=1.1),
    ]
    enemies=[
        dict(type='cat',     x=5*TILE, y=17*TILE,pl=2*TILE,pr=8*TILE),
        dict(type='big_cat', x=14*TILE,y=17*TILE,pl=11*TILE,pr=16*TILE),
        dict(type='mailman', x=22*TILE,y=17*TILE,pl=19*TILE,pr=25*TILE),
        dict(type='cat',     x=31*TILE,y=8*TILE, pl=27*TILE,pr=32*TILE),
        dict(type='raccoon', x=47*TILE,y=17*TILE,pl=44*TILE,pr=50*TILE),
        dict(type='big_cat', x=56*TILE,y=8*TILE, pl=53*TILE,pr=58*TILE),
        dict(type='dogcatcher',x=64*TILE,y=12*TILE,pl=61*TILE,pr=66*TILE),
    ]
    return dict(map=m,rows=R,cols=C2,coins=coins,checkpoints=checkpoints,
        enemies=enemies,mplatforms=mplatforms,boss=None,
        world=4, name="Level 4: Midnight Alley",
        story=["The city sleeps... but the alley never does.",
               "Ice patches make every step treacherous.",
               "The Dog Catcher scouts have been sent to capture Yoshi!",
               "Their nets are HUGE — dodge carefully!",
               "Fire traps line the gutters. Keep moving!"],
        player_start=(2*TILE,17*TILE), gravity=GRAVITY_DEFAULT)

def _build_l5():
    """Underground Sewers — toxic water, rats, conveyors"""
    R,C2=22,65
    m=_base(R,C2)
    _flat_ground(m,18,R,0,C2,T_STONE,T_STONE)
    # Cave walls
    for y in range(3,19): m[y][0]=T_METAL; m[y][C2-1]=T_METAL
    # Platforms
    _platform(m,15,3,9, T_STONE)
    _platform(m,13,12,18,T_STONE)
    _platform(m,11,21,26,T_CRATE)
    _platform(m,9, 29,35,T_STONE)
    _platform(m,13,38,44,T_STONE)
    _platform(m,10,47,53,T_CRATE)
    _platform(m,14,56,62,T_STONE)
    # Conveyors
    for x in range(6,12):  m[17][x]=T_CONVEYOR_R
    for x in range(28,34): m[17][x]=T_CONVEYOR_L
    # Toxic pools
    for x in range(18,22):
        for y in range(18,R): m[y][x]=T_EMPTY
        m[17][x]=T_TOXIC
    for x in range(53,57):
        for y in range(18,R): m[y][x]=T_EMPTY
        m[17][x]=T_TOXIC
    # Ceiling with stalactites (spikes downward)
    for x in range(10,15): m[4][x]=T_STONE
    for x in range(35,40): m[4][x]=T_STONE
    # Kennel
    m[13][62]=T_KENNEL; m[14][62]=T_EMPTY
    coins=[]
    for x in range(3,9):   coins.append((x*TILE+TILE//2,14*TILE,'bone'))
    for x in range(21,26): coins.append((x*TILE+TILE//2,10*TILE,'big_bone'))
    for x in range(29,35): coins.append((x*TILE+TILE//2, 8*TILE,'bone'))
    for x in range(47,53): coins.append((x*TILE+TILE//2, 9*TILE,'bone'))
    coins.append((31*TILE,8*TILE,'star'))
    checkpoints=[(19*TILE,18*TILE),(46*TILE,18*TILE)]
    mplatforms=[
        dict(x=24*TILE,y=16*TILE,w=TILE*3,color=C["dkgray"],path='h',amp=60,spd=1.3),
        dict(x=51*TILE,y=14*TILE,w=TILE*3,color=C["dkgray"],path='v',amp=40,spd=1.4),
    ]
    enemies=[
        dict(type='rat',     x=6*TILE, y=17*TILE,pl=3*TILE,pr=9*TILE),
        dict(type='rat',     x=15*TILE,y=17*TILE,pl=12*TILE,pr=18*TILE),
        dict(type='raccoon', x=23*TILE,y=10*TILE,pl=21*TILE,pr=26*TILE),
        dict(type='rat',     x=31*TILE,y=8*TILE, pl=29*TILE,pr=34*TILE),
        dict(type='dogcatcher',x=41*TILE,y=12*TILE,pl=38*TILE,pr=44*TILE),
        dict(type='rat',     x=50*TILE,y=9*TILE, pl=47*TILE,pr=52*TILE),
        dict(type='mailman', x=60*TILE,y=13*TILE,pl=56*TILE,pr=62*TILE),
    ]
    return dict(map=m,rows=R,cols=C2,coins=coins,checkpoints=checkpoints,
        enemies=enemies,mplatforms=mplatforms,boss=None,
        world=6, name="Level 5: The Sewers",
        story=["Yoshi ventures underground... into the city's dark sewers.",
               "Rats are EVERYWHERE. They are small but vicious.",
               "Conveyor belts will push you off platforms!",
               "Watch out for the toxic pools — one touch and it stings!",
               "The Dog Catchers have been doubled. Barksworth is watching."],
        player_start=(2*TILE,17*TILE), gravity=GRAVITY_DEFAULT)

def _build_l6():
    """Sunset Rooftops — acrobatic, wind gusts, dangerous drops"""
    R,C2=20,75
    m=_base(R,C2)
    # No ground — all rooftops!
    _flat_ground(m,16,R,0,6, T_METAL, T_METAL)
    _flat_ground(m,13,R,8,16, T_METAL, T_METAL)
    _flat_ground(m,11,R,18,26, T_METAL, T_METAL)
    _flat_ground(m,9, R,28,36, T_METAL, T_METAL)
    _flat_ground(m,13,R,38,45, T_METAL, T_METAL)
    _flat_ground(m,11,R,47,54, T_METAL, T_METAL)
    _flat_ground(m,9, R,56,64, T_METAL, T_METAL)
    _flat_ground(m,14,R,66,74, T_METAL, T_METAL)
    # Water towers, vents etc (decorative BONE platforms)
    _platform(m,11,2,5, T_BONE)
    _platform(m,8, 10,14,T_BONE)
    _platform(m,6, 22,26,T_STONE)
    _platform(m,7, 30,34,T_BONE)
    _platform(m,5, 48,52,T_STONE)
    _platform(m,7, 58,62,T_BONE)
    # Spikes on rooftop edges
    m[15][6]=T_SPIKE; m[15][7]=T_SPIKE
    m[12][16]=T_SPIKE; m[12][17]=T_SPIKE
    # Kennel on last rooftop
    m[13][72]=T_KENNEL; m[14][72]=T_EMPTY
    coins=[]
    for x in range(0,6):   coins.append((x*TILE+TILE//2,15*TILE,'bone'))
    for x in range(8,16):  coins.append((x*TILE+TILE//2,12*TILE,'bone'))
    for x in range(28,36): coins.append((x*TILE+TILE//2, 8*TILE,'big_bone'))
    for x in range(56,64): coins.append((x*TILE+TILE//2, 8*TILE,'bone'))
    coins.append((24*TILE,5*TILE,'star'))
    coins.append((50*TILE,4*TILE,'star'))
    checkpoints=[(26*TILE,15*TILE),(55*TILE,15*TILE)]
    mplatforms=[
        dict(x=17*TILE,y=14*TILE,w=TILE*2,color=C["dkgray"],path='h',amp=50,spd=2.0),
        dict(x=45*TILE,y=12*TILE,w=TILE*2,color=C["dkgray"],path='v',amp=60,spd=1.8),
        dict(x=64*TILE,y=13*TILE,w=TILE*2,color=C["steel"],path='h',amp=40,spd=2.2),
    ]
    enemies=[
        dict(type='cat',      x=3*TILE, y=15*TILE,pl=0*TILE,pr=5*TILE),
        dict(type='big_cat',  x=12*TILE,y=12*TILE,pl=9*TILE,pr=15*TILE),
        dict(type='dogcatcher',x=22*TILE,y=10*TILE,pl=19*TILE,pr=25*TILE),
        dict(type='mailman',  x=32*TILE,y=8*TILE, pl=29*TILE,pr=35*TILE),
        dict(type='big_cat',  x=43*TILE,y=12*TILE,pl=39*TILE,pr=44*TILE),
        dict(type='dogcatcher',x=51*TILE,y=10*TILE,pl=48*TILE,pr=53*TILE),
        dict(type='raccoon',  x=60*TILE,y=8*TILE, pl=57*TILE,pr=63*TILE),
        dict(type='dogcatcher',x=70*TILE,y=13*TILE,pl=67*TILE,pr=73*TILE),
    ]
    return dict(map=m,rows=R,cols=C2,coins=coins,checkpoints=checkpoints,
        enemies=enemies,mplatforms=mplatforms,boss=None,
        world=7, name="Level 6: Sunset Rooftops",
        story=["High above the city, Yoshi leaps across rooftops at golden hour.",
               "One wrong step means a LONG fall down.",
               "Dog Catchers patrol up here — they called in backup!",
               "The moving platforms are faster than ever.",
               "The Animal Control HQ is visible on the horizon..."],
        player_start=(2*TILE,15*TILE), gravity=GRAVITY_DEFAULT)

def _build_l7():
    """The Pound Exterior — reinforced obstacles"""
    R,C2=22,65
    m=_base(R,C2)
    _flat_ground(m,18,R,0,C2,T_METAL,T_METAL)
    for y in range(3,19): m[y][0]=T_METAL; m[y][C2-1]=T_METAL
    # Platform gauntlet
    _platform(m,15,3,8, T_METAL)
    _platform(m,13,10,15,T_METAL)
    _platform(m,11,17,22,T_CRATE)
    _platform(m,9, 24,30,T_METAL)
    _platform(m,7, 33,38,T_METAL)
    _platform(m,10,40,46,T_CRATE)
    _platform(m,13,48,54,T_METAL)
    _platform(m,11,56,62,T_METAL)
    # Lava pools
    for x in range(8,11):
        for y in range(18,R): m[y][x]=T_EMPTY
        m[17][x]=T_LAVA
    for x in range(30,34):
        for y in range(18,R): m[y][x]=T_EMPTY
        m[17][x]=T_LAVA
    for x in range(54,57):
        for y in range(18,R): m[y][x]=T_EMPTY
        m[17][x]=T_LAVA
    # Spikes on ceiling in spots
    for x in range(17,22): m[3][x]=T_SPIKE
    for x in range(40,46): m[3][x]=T_SPIKE
    # Conveyors
    for x in range(24,30): m[17][x]=T_CONVEYOR_R
    for x in range(48,54): m[17][x]=T_CONVEYOR_L
    # Kennel (door to the Pound)
    m[17][63]=T_KENNEL; m[18][63]=T_EMPTY
    coins=[]
    for x in range(3,8):   coins.append((x*TILE+TILE//2,14*TILE,'bone'))
    for x in range(17,22): coins.append((x*TILE+TILE//2,10*TILE,'bone'))
    for x in range(33,38): coins.append((x*TILE+TILE//2, 6*TILE,'big_bone'))
    for x in range(56,62): coins.append((x*TILE+TILE//2,10*TILE,'bone'))
    coins.append((35*TILE,6*TILE,'star'))
    checkpoints=[(16*TILE,18*TILE),(39*TILE,18*TILE)]
    mplatforms=[
        dict(x=11*TILE,y=16*TILE,w=TILE*3,color=C["pound_wall"],path='v',amp=50,spd=1.5),
        dict(x=44*TILE,y=14*TILE,w=TILE*3,color=C["pound_wall"],path='h',amp=50,spd=1.7),
    ]
    enemies=[
        dict(type='dogcatcher',x=5*TILE, y=17*TILE,pl=3*TILE,pr=8*TILE),
        dict(type='big_cat',   x=13*TILE,y=12*TILE,pl=10*TILE,pr=15*TILE),
        dict(type='raccoon',   x=20*TILE,y=10*TILE,pl=17*TILE,pr=22*TILE),
        dict(type='dogcatcher',x=27*TILE,y=8*TILE, pl=24*TILE,pr=30*TILE),
        dict(type='big_cat',   x=36*TILE,y=6*TILE, pl=33*TILE,pr=38*TILE),
        dict(type='dogcatcher',x=43*TILE,y=9*TILE, pl=40*TILE,pr=46*TILE),
        dict(type='raccoon',   x=51*TILE,y=12*TILE,pl=48*TILE,pr=54*TILE),
        dict(type='dogcatcher',x=59*TILE,y=10*TILE,pl=56*TILE,pr=62*TILE),
    ]
    return dict(map=m,rows=R,cols=C2,coins=coins,checkpoints=checkpoints,
        enemies=enemies,mplatforms=mplatforms,boss=None,
        world=5, name="Level 7: The Pound — Exterior",
        story=["Yoshi stands before the towering walls of Animal Control HQ.",
               "Lava traps line the courtyard. Conveyors push you back.",
               "The Dog Catchers have been armed with heavy-duty nets.",
               "Push through! Officer Barksworth is just beyond those walls!",
               "Find all the caged dogs and FREE them on your way through!"],
        player_start=(2*TILE,17*TILE), gravity=GRAVITY_DEFAULT)

def _build_l8():
    """FINAL BOSS — Officer Barksworth"""
    R,C2=24,58
    m=_base(R,C2)
    _flat_ground(m,20,R,0,C2,T_METAL,T_METAL)
    # Thick arena walls
    for y in range(4,21):
        for dx in range(3):
            m[y][dx]=T_METAL; m[y][C2-1-dx]=T_METAL
    # Cage decorations up top
    for x in range(4,C2-4): m[4][x]=T_METAL
    # Platforms for combat
    _platform(m,16,5,13, T_BONE)
    _platform(m,13,14,21,T_STONE)
    _platform(m,10,22,29,T_BONE)
    _platform(m,13,30,37,T_STONE)
    _platform(m,16,38,46,T_BONE)
    _platform(m,8, 19,31,T_BONE)  # top platform
    # Lava moat on edges
    for x in range(3,6):
        for y in range(20,R): m[y][x]=T_EMPTY
        m[19][x]=T_LAVA
    for x in range(52,55):
        for y in range(20,R): m[y][x]=T_EMPTY
        m[19][x]=T_LAVA
    # Spikes bottom corners
    m[19][3]=T_SPIKE; m[19][4]=T_SPIKE
    m[19][53]=T_SPIKE; m[19][54]=T_SPIKE
    # Decorative cages (FENCE tiles)
    for y in range(7,14):
        m[y][4]=T_CAGE if T_CAGE < 40 else T_FENCE
        m[y][C2-5]=T_CAGE if T_CAGE < 40 else T_FENCE
    coins=[]
    for x in range(5,13):  coins.append((x*TILE+TILE//2,15*TILE,'bone'))
    for x in range(22,29): coins.append((x*TILE+TILE//2, 9*TILE,'big_bone'))
    for x in range(38,46): coins.append((x*TILE+TILE//2,15*TILE,'bone'))
    coins.append((28*TILE,7*TILE,'star'))
    coins.append((20*TILE,7*TILE,'heart'))
    checkpoints=[(4*TILE,20*TILE)]
    mplatforms=[
        dict(x=21*TILE,y=17*TILE,w=TILE*3,color=C["pound_wall"],path='h',amp=55,spd=1.2),
    ]
    enemies=[
        dict(type='dogcatcher',x=9*TILE, y=19*TILE,pl=5*TILE,pr=12*TILE),
        dict(type='dogcatcher',x=44*TILE,y=19*TILE,pl=38*TILE,pr=46*TILE),
    ]
    boss=dict(type='animal_control', x=42*TILE, y=19*TILE)
    return dict(map=m,rows=R,cols=C2,coins=coins,checkpoints=checkpoints,
        enemies=enemies,mplatforms=mplatforms,boss=boss,
        world=8, name="Level 8: FINAL BOSS — Officer Barksworth!",
        story=["Yoshi bursts through the doors of Animal Control HQ!",
               "Officer Barksworth stands before rows of captured dogs in cages!",
               "'NO MORE RUNNING, MUTT!' he bellows, revving the capture van!",
               "He uses NETS, TRANQ DARTS, calls BACKUP, and drives his VAN in Phase 2!",
               "Hit him 10 times to FREE every dog and SAVE the city! Yoshi is counting on you!"],
        player_start=(5*TILE,19*TILE), gravity=GRAVITY_DEFAULT)


# ══════════════════════════════════════════════════════════════
#  PLAYER
# ══════════════════════════════════════════════════════════════
class Player:
    JUMP_FORCE   = -15.0
    DJUMP_FORCE  = -13.5
    WALK_SPEED   =  6.0
    DASH_SPEED   = 14.0
    DASH_FRAMES  = 12
    DASH_CD      = 38
    COYOTE_TIME  = 8
    JUMP_BUFFER  = 10
    INVULN_TIME  = 80
    MAX_FALL     = 18.0
    MAX_HP       = 5

    def __init__(self, x, y):
        self.x=float(x); self.y=float(y)
        self.vx=0.0; self.vy=0.0
        self.w=28; self.h=38
        self.facing=1
        self.on_ground=False
        self.on_ice=False
        self.on_conveyor=0  # -1, 0, 1
        self.riding_platform=None
        self.jumps=2
        self.coyote=0; self.jbuf=0
        self.dashing=False; self.dash_t=0; self.dash_cd=0; self.dash_dir=1
        self.invuln=0
        self.hp=self.MAX_HP; self.max_hp=self.MAX_HP
        self.score=0; self.bones=0; self.stars=0
        self.frame=0; self.state="idle"
        self.bark_t=0; self.bark_cd=0
        self.bark_proj=[]
        self.dead=False; self.die_t=0
        self.hit_flash=False

    @property
    def rect(self):
        return pygame.Rect(self.x-self.w//2, self.y-self.h, self.w, self.h)

    def jump(self, is_double=False):
        self.vy = self.DJUMP_FORCE if is_double else self.JUMP_FORCE
        self.jbuf=0; self.coyote=0
        if is_double:
            sfx("djump")
            emit_burst(self.x, self.y, [C["white"],C["ice"],(200,200,255)],
                n=14, vy=-2.5, size=5)
        else:
            sfx("jump")
            emit(self.x, self.y, C["white"], n=5, vy=-1.5, size=4)

    def handle_input(self, keys):
        if self.dead: return
        l = keys[pygame.K_LEFT]  or keys[pygame.K_a]
        r = keys[pygame.K_RIGHT] or keys[pygame.K_d]
        j = keys[pygame.K_z]     or keys[pygame.K_SPACE] or keys[pygame.K_UP] or keys[pygame.K_w]
        d = keys[pygame.K_c]     or keys[pygame.K_LSHIFT]
        b = keys[pygame.K_x]     or keys[pygame.K_j]

        # Dash
        if d and self.dash_cd<=0 and not self.dashing:
            self.dashing=True; self.dash_t=self.DASH_FRAMES
            self.dash_cd=self.DASH_CD; self.dash_dir=self.facing
            self.vy=0; sfx("dash")
            emit_burst(self.x, self.y-18, [C["ice"],C["white"],(180,220,255)],
                n=10, size=5, vx=-self.facing*2)

        # Bark
        if b and self.bark_cd<=0:
            self.bark_t=18; self.bark_cd=22
            sfx("bark")
            self.bark_proj.append(Proj(
                self.x+self.facing*18, self.y-18,
                self.facing*11.0, -0.3,
                C["yellow"], 8, 1, 'player', gravity=0.04, life=2.5))
            emit(self.x+self.facing*24, self.y-18, C["yellow"],
                n=5, vx=self.facing*4, vy=-1, size=4)

        if self.jbuf>0: self.jbuf-=1

        if self.on_ground:
            self.coyote=self.COYOTE_TIME; self.jumps=2
        elif self.coyote>0:
            self.coyote-=1

        # Horizontal
        if r: self.facing=1
        if l: self.facing=-1

    def update(self, keys, tiles, rows, cols, grav, mplatforms, hazard_cb):
        if self.dead:
            self.die_t+=1; self.vy+=grav; self.y+=self.vy
            return

        self.frame+=1
        if self.invuln>0: self.invuln-=1
        if self.bark_cd>0: self.bark_cd-=1
        if self.bark_t>0: self.bark_t-=1
        if self.dash_cd>0: self.dash_cd-=1
        self.hit_flash = self.invuln>0 and self.invuln%6<3

        l = keys[pygame.K_LEFT]  or keys[pygame.K_a]
        r = keys[pygame.K_RIGHT] or keys[pygame.K_d]
        j = keys[pygame.K_z]     or keys[pygame.K_SPACE] or keys[pygame.K_UP] or keys[pygame.K_w]

        # Jump buffering
        if j: self.jbuf = self.JUMP_BUFFER

        # Dash movement
        if self.dashing:
            self.vx = self.DASH_SPEED * self.dash_dir
            self.vy = 0
            self.dash_t -= 1
            if self.dash_t<=0: self.dashing=False; self.vx*=0.35
        else:
            # Horizontal movement
            accel = 0.7  if self.on_ice else 2.0
            fric  = 0.65 if self.on_ice else 0.72
            ms    = self.WALK_SPEED

            if r: self.vx = min(self.vx+accel, ms)
            elif l: self.vx = max(self.vx-accel, -ms)
            else: self.vx *= fric
            if abs(self.vx)<0.25: self.vx=0

            # Conveyor
            if self.on_ground and self.on_conveyor!=0:
                self.vx += self.on_conveyor * 2.0

            # Jump
            if self.jbuf>0:
                if self.coyote>0:
                    self.jump(False)
                elif self.jumps>0:
                    self.jumps-=1
                    self.jump(True)

            # Variable jump height
            if not j and self.vy<-5: self.vy+=2.5

        # Gravity
        if not self.dashing:
            self.vy = min(self.vy+grav, self.MAX_FALL)

        # Reset per-frame flags
        self.on_ground=False; self.on_ice=False; self.on_conveyor=0

        # Move and resolve collisions
        # Platform riding
        self.riding_platform = None
        for mp in mplatforms:
            if (self.y >= mp.rect.top and self.y <= mp.rect.top+16 and
                    self.x > mp.rect.left-4 and self.x < mp.rect.right+4):
                self.x += mp.vx; self.y += mp.vy
                self.on_ground=True; self.riding_platform=mp
                self.vy=max(0,self.vy); self.jumps=2; self.coyote=self.COYOTE_TIME

        self.x += self.vx
        self._res_x(tiles, rows, cols)
        self.y += self.vy
        self._res_y(tiles, rows, cols)

        # Bark projectiles
        self.bark_proj = [p for p in self.bark_proj if p.alive]
        for p in self.bark_proj: p.update(tiles, rows, cols)

        # Determine animation state
        if self.dashing:           self.state="dash"
        elif self.bark_t>0:        self.state="attack"
        elif not self.on_ground:   self.state="jump"
        elif abs(self.vx)>0.8:     self.state="run"
        else:                      self.state="idle"

        # Hazard check
        hazard_cb(self)

        # Fall death
        if self.y > rows*TILE+120:
            self.hurt(99)

    def _res_x(self, tiles, rows, cols):
        hw=self.w//2
        for ty2 in [int((self.y-self.h+2)//TILE), int((self.y-2)//TILE)]:
            if not 0<=ty2<rows: continue
            for sign, tx2 in [(1,int((self.x+hw)//TILE)),(-1,int((self.x-hw-1)//TILE))]:
                if 0<=tx2<cols and tiles[ty2][tx2] in SOLID:
                    if sign==1 and self.vx>0: self.x=tx2*TILE-hw; self.vx=0
                    elif sign==-1 and self.vx<0: self.x=(tx2+1)*TILE+hw; self.vx=0

    def _res_y(self, tiles, rows, cols):
        hw=self.w//2-2
        if self.vy>0:
            ty2=int(self.y//TILE)
            if 0<=ty2<rows:
                for tx2 in [int((self.x-hw)//TILE), int((self.x+hw)//TILE)]:
                    if 0<=tx2<cols:
                        t=tiles[ty2][tx2]
                        if t in SOLID:
                            if self.vy>5: sfx("land"); emit(self.x,self.y,C["ltgray"],n=4,size=3)
                            self.y=ty2*TILE; self.vy=0; self.on_ground=True
                            self.jumps=2; self.coyote=self.COYOTE_TIME
                            self.on_ice = (t==T_ICE)
                            if t in (T_CONVEYOR_R,T_CONVEYOR_L):
                                self.on_conveyor = 1 if t==T_CONVEYOR_R else -1
                        elif t in ONEWAY and self.vy>0:
                            prev_y=self.y-self.vy
                            if prev_y<=ty2*TILE+14:
                                self.y=ty2*TILE; self.vy=0; self.on_ground=True
                                self.jumps=2; self.coyote=self.COYOTE_TIME
        elif self.vy<0:
            ty2=int((self.y-self.h)//TILE)
            if 0<=ty2<rows:
                for tx2 in [int((self.x-hw)//TILE), int((self.x+hw)//TILE)]:
                    if 0<=tx2<cols and tiles[ty2][tx2] in SOLID:
                        self.y=(ty2+1)*TILE+self.h; self.vy=0

    def hurt(self, dmg=1):
        if self.invuln>0: return
        self.hp=max(0,self.hp-dmg)
        self.invuln=self.INVULN_TIME
        sfx("hurt"); SFX_OBJ.flash(C["red"],80)
        emit_burst(self.x, self.y-20, [C["red"],C["pink"]], n=14, size=5)
        if self.hp<=0:
            self.hp=0; self.dead=True; self.vy=-10
            sfx("death"); SFX_OBJ.shake(20,9)

    def draw(self, surf, cx, cy):
        if self.hit_flash: return
        draw_dog(surf, int(self.x-cx), int(self.y-cy),
                 self.facing, self.state, self.frame,
                 size=1.0+(0.08 if self.dashing else 0),
                 hit_flash=self.hit_flash)
        for p in self.bark_proj:
            p.draw(surf, cx, cy)


# ══════════════════════════════════════════════════════════════
#  HUD
# ══════════════════════════════════════════════════════════════
def draw_hud(surf, player, lvl_name, boss, checkpoints):
    # Semi-transparent background strip
    hud_s = pygame.Surface((W,44), pygame.SRCALPHA)
    hud_s.fill((0,0,0,90))
    surf.blit(hud_s,(0,0))

    # HP paw prints
    for i in range(player.max_hp):
        px2=12+i*38; py2=22
        a = (220,80,80) if i<player.hp else (55,55,55)
        pygame.draw.circle(surf, a, (px2,py2), 10)
        for dx2,dy2 in [(-4,-9),(4,-9),(-9,-5),(9,-5)]:
            pygame.draw.circle(surf, a, (px2+dx2,py2+dy2), 4)
        if i<player.hp:
            pygame.draw.circle(surf, lerpC(a,C["white"],0.4), (px2-3,py2-3), 3)

    # Bones & Stars
    txt(surf, f"x{player.bones}", "hud", C["bone"], 212, 8)
    # Small bone icon
    pygame.draw.circle(surf, C["gold"],(200,20),7)
    pygame.draw.circle(surf, C["gold"],(188,20),7)
    pygame.draw.rect(surf, C["gold"],(191,16,12,8))

    txt(surf, f"x{player.stars}", "hud", C["yellow"], 310, 8)
    # Star icon
    s_pts=[]
    for si in range(5):
        ang=math.radians(si*72-90)
        s_pts.append((296+int(math.cos(ang)*10), 20+int(math.sin(ang)*10)))
        ang2=math.radians(si*72+36-90)
        s_pts.append((296+int(math.cos(ang2)*5), 20+int(math.sin(ang2)*5)))
    pygame.draw.polygon(surf, C["yellow"], s_pts)

    # Score
    txt(surf, f"{player.score}", "hud", C["white"], W//2, 8, anchor="center")

    # Level name
    txt(surf, lvl_name, "tiny", C["cream"], W//2, 30, anchor="center")

    # Dash meter (right side)
    dash_pct = max(0.0, 1-(player.dash_cd/player.DASH_CD)) if player.dash_cd>0 else 1.0
    dm_x=W-110; dm_y=8; dm_w=90; dm_h=12
    pygame.draw.rect(surf, C["dkgray"],(dm_x,dm_y,dm_w,dm_h),border_radius=5)
    pygame.draw.rect(surf, lerpC(C["dkblue"],C["ice"],dash_pct),
        (dm_x,dm_y,int(dm_w*dash_pct),dm_h), border_radius=5)
    pygame.draw.rect(surf, C["white"],(dm_x,dm_y,dm_w,dm_h),1,border_radius=5)
    txt(surf, "DASH", "tiny", C["white"], dm_x-2, dm_y+1)

    # Jump meter
    jm_x=W-110; jm_y=26; jm_w=90; jm_h=10
    pygame.draw.rect(surf, C["dkgray"],(jm_x,jm_y,jm_w,jm_h),border_radius=4)
    jc=C["green"] if player.jumps>=2 else (C["yellow"] if player.jumps==1 else C["dkgray"])
    pygame.draw.rect(surf, jc,(jm_x,jm_y,int(jm_w*(player.jumps/2)),jm_h),border_radius=4)
    pygame.draw.rect(surf, C["white"],(jm_x,jm_y,jm_w,jm_h),1,border_radius=4)
    txt(surf, "JUMP", "tiny", C["white"], jm_x-2, jm_y+1)

    # Checkpoint indicators
    for cp in checkpoints:
        if cp.activated:
            ci = pygame.Surface((12,12), pygame.SRCALPHA)
            pygame.draw.circle(ci, C["green"],(6,6),5)
            surf.blit(ci, (W-125, 42))
            break


# ══════════════════════════════════════════════════════════════
#  POPUP MESSAGE SYSTEM
# ══════════════════════════════════════════════════════════════
class PopupMsg:
    def __init__(self):
        self.msgs = []

    def add(self, text, color=C["yellow"], dur=90, size="med"):
        self.msgs.append({"text":text,"color":color,"dur":dur,"t":0,"size":size})

    def update_draw(self, surf):
        keep=[]
        for i,m in enumerate(self.msgs):
            m["t"]+=1
            alpha = min(255, (m["dur"]-m["t"])*8, m["t"]*8)
            ys = H//2 - 80 - i*42
            ts = F[m["size"]].render(m["text"], True, m["color"])
            ts.set_alpha(alpha)
            surf.blit(ts, (W//2-ts.get_width()//2, ys))
            if m["t"] < m["dur"]: keep.append(m)
        self.msgs = keep

popup = PopupMsg()


# ══════════════════════════════════════════════════════════════
#  GAME MANAGER
# ══════════════════════════════════════════════════════════════
class Game:
    S_TITLE     = "title"
    S_STORY     = "story"
    S_PLAY      = "play"
    S_BOSS_WARN = "boss_warn"
    S_LEVEL_WIN = "level_win"
    S_GAME_WIN  = "game_win"
    S_GAME_OVER = "game_over"
    S_PAUSE     = "pause"
    NUM_LEVELS  = 8

    def __init__(self):
        self.state   = self.S_TITLE
        self.lvl_idx = 0
        self.saved_score = 0
        self.saved_bones = 0
        self.saved_stars = 0
        self.title_frame = 0
        self.story_idx   = 0
        self.story_timer = 0
        self.win_t  = 0
        self.over_t = 0
        self.boss_warn_t = 0
        self._setup_level(0)

    def _setup_level(self, idx):
        global _particles
        _particles = []
        data = make_level(idx)
        self.data = data
        self.tiles    = data["map"]
        self.rows     = data["rows"]
        self.cols     = data["cols"]
        self.world    = data["world"]
        self.grav     = data["gravity"]

        px, py = data["player_start"]
        self.player   = Player(px, py)
        self.player.score = self.saved_score
        self.player.bones = self.saved_bones
        self.player.stars = self.saved_stars

        self.coins    = [Coin(x,y,k) for x,y,k in data.get("coins",[])]
        self.checkpoints = [Checkpoint(x,y) for x,y in data.get("checkpoints",[])]
        self.checkpoint_pos = data["player_start"]  # last activated checkpoint
        self.enemies  = [Enemy(e["type"],e["x"],e["y"],
                               e.get("pl"),e.get("pr")) for e in data.get("enemies",[])]
        bdata = data.get("boss")
        if bdata:
            if bdata["type"]=="rex":
                self.boss = BossRex(bdata["x"],bdata["y"])
            else:
                self.boss = BossAnimalControl(bdata["x"],bdata["y"])
        else:
            self.boss = None

        self.mplatforms = []
        for mp in data.get("mplatforms",[]):
            self.mplatforms.append(
                MovingPlatform(mp["x"],mp["y"],mp["w"],mp["color"],
                               mp.get("path","h"),mp.get("amp",80),mp.get("spd",1.2)))

        self.cam_x = 0.0; self.cam_y = 0.0
        self.frame = 0
        self.story_lines = data.get("story",[])
        self.story_idx   = 0
        self.story_timer = 0
        self.win_t  = 0
        self.over_t = 0
        self.boss_warned = False

        self.state = self.S_STORY

    def _restart_level(self):
        # Respawn at last checkpoint, keep score/bones
        self.saved_score = self.player.score
        self.saved_bones = self.player.bones
        self.saved_stars = self.player.stars
        self._setup_level(self.lvl_idx)
        px, py = self.checkpoint_pos
        self.player.x = float(px)
        self.player.y = float(py)
        self.state = self.S_PLAY

    def handle_event(self, event):
        if event.type != pygame.KEYDOWN: return
        k = event.key

        if self.state == self.S_TITLE:
            if k in (pygame.K_RETURN, pygame.K_SPACE, pygame.K_z):
                self._setup_level(0)

        elif self.state == self.S_STORY:
            if k in (pygame.K_RETURN, pygame.K_SPACE, pygame.K_z, pygame.K_x):
                self.story_idx += 1
                if self.story_idx >= len(self.story_lines):
                    self.state = self.S_PLAY

        elif self.state == self.S_PLAY:
            if k == pygame.K_ESCAPE: self.state = self.S_PAUSE

        elif self.state == self.S_PAUSE:
            if k == pygame.K_ESCAPE: self.state = self.S_PLAY
            if k == pygame.K_r:      self._restart_level()

        elif self.state == self.S_GAME_OVER:
            if k in (pygame.K_RETURN, pygame.K_SPACE):
                self.saved_score=max(0,self.saved_score-500)
                self._restart_level()

        elif self.state == self.S_LEVEL_WIN:
            if k in (pygame.K_RETURN, pygame.K_SPACE) and self.win_t > 80:
                self.saved_score = self.player.score
                self.saved_bones = self.player.bones
                self.saved_stars = self.player.stars
                self.lvl_idx += 1
                if self.lvl_idx >= self.NUM_LEVELS:
                    self.state = self.S_GAME_WIN
                else:
                    self._setup_level(self.lvl_idx)

        elif self.state == self.S_GAME_WIN:
            if k in (pygame.K_RETURN, pygame.K_SPACE):
                self.__init__()

        elif self.state == self.S_BOSS_WARN:
            if k in (pygame.K_RETURN, pygame.K_SPACE, pygame.K_z):
                self.state = self.S_PLAY

    def update(self):
        self.frame += 1
        SFX_OBJ.shake_t = max(0, SFX_OBJ.shake_t-1)

        if self.state in (self.S_TITLE, self.S_STORY, self.S_PAUSE,
                           self.S_GAME_OVER, self.S_LEVEL_WIN, self.S_GAME_WIN,
                           self.S_BOSS_WARN):
            if self.state == self.S_TITLE: self.title_frame+=1
            if self.state == self.S_STORY: self.story_timer+=1
            if self.state == self.S_LEVEL_WIN:
                self.win_t+=1
                emit_burst(random.randint(0,W), random.randint(0,H//2),
                    [C["gold"],C["yellow"],C["green"],C["white"]], n=2, vy=-2, size=5)
            if self.state == self.S_GAME_WIN:
                emit_burst(random.randint(0,W), random.randint(0,H),
                    [C["gold"],C["red"],C["green"],C["yellow"],C["pink"]], n=3, vy=-3, size=7)
            return

        if self.state == self.S_PLAY:
            keys = pygame.key.get_pressed()
            self.player.handle_input(keys)
            self.player.update(keys, self.tiles, self.rows, self.cols,
                                self.grav, self.mplatforms, self._hazard_cb)

            # Moving platforms
            for mp in self.mplatforms: mp.update()

            # Enemies
            for e in list(self.enemies):
                e.update(self.tiles, self.rows, self.cols, self.player, self.grav)

            # Boss
            if self.boss:
                self.boss.update(self.tiles, self.rows, self.cols, self.player, self.grav)
                # Check summon flag
                if hasattr(self.boss, '_summon_flag') and self.boss._summon_flag:
                    self.boss._summon_flag = False
                    side = random.choice([-1,1])
                    self.enemies.append(Enemy(
                        random.choice(['dogcatcher','raccoon']),
                        self.boss.x + side*100,
                        self.boss.y,
                        self.boss.x + side*50,
                        self.boss.x + side*200))

            # Boss warning
            if self.boss and not self.boss_warned and self.boss.state=="intro":
                if not self.boss.intro_done if hasattr(self.boss,'intro_done') else True:
                    pass
                self.boss_warned = True

            # Collisions: player vs enemies
            for e in self.enemies:
                if not e.alive: continue
                if self.player.rect.colliderect(e.rect):
                    if (self.player.vy > 2 and
                            self.player.y < e.y - self.player.h*0.4):
                        e.hit(1)
                        self.player.vy = -11
                        self.player.score += e.score
                        popup.add(f"+{e.score} STOMP!", C["gold"])
                        sfx("stomp")
                    else:
                        self.player.hurt(1)

                # Player bark vs enemy
                for p in list(self.player.bark_proj):
                    if p.alive and p.rect.colliderect(e.rect):
                        e.hit(1); p.alive=False
                        self.player.score += e.score//2

                # Enemy projs vs player
                for ep in list(e.projs):
                    if ep.alive and ep.rect.colliderect(self.player.rect):
                        self.player.hurt(ep.dmg); ep.alive=False

            # Collisions: player vs boss
            if self.boss and not self.boss.defeated:
                if self.player.rect.colliderect(self.boss.rect):
                    if (self.player.vy > 3 and
                            self.player.y < self.boss.y - self.boss.h*0.35):
                        if self.boss.hit(1):
                            self.player.vy=-13
                            self.player.score += 500
                            popup.add("+500!", C["orange"])
                    else:
                        self.player.hurt(1)

                for p in list(self.player.bark_proj):
                    if p.alive and p.rect.colliderect(self.boss.rect):
                        if self.boss.hit(1):
                            p.alive=False
                            self.player.score+=300
                            popup.add("+300!", C["yellow"])

                for bp in list(self.boss.projs):
                    if bp.alive and bp.rect.colliderect(self.player.rect):
                        self.player.hurt(bp.dmg); bp.alive=False; SFX_OBJ.flash(C["red"],40)

                if self.boss.defeated and self.boss.defeat_t==1:
                    popup.add("BOSS DEFEATED! +3000", C["gold"], 180, "big")
                    self.player.score+=3000

            # Coins
            for c in self.coins:
                c.update()
                if c.alive and c.rect.colliderect(self.player.rect):
                    c.alive=False; sfx("coin")
                    if c.kind=='bone' or c.kind=='big_bone':
                        self.player.bones+=1
                        v=200 if c.kind=='big_bone' else 100
                        self.player.score+=v
                        popup.add(f"+{v}", C["gold"])
                    elif c.kind=='heart':
                        self.player.hp=min(self.player.max_hp, self.player.hp+1)
                        popup.add("+1 HP!", C["pink"]); sfx("powerup")
                    elif c.kind=='star':
                        self.player.stars+=1
                        self.player.score+=500
                        popup.add("+500 STAR!", C["yellow"]); sfx("powerup")
                        SFX_OBJ.flash(C["yellow"],80)
                    emit_burst(c.x, c.y, [C["gold"],C["yellow"],C["white"]], n=12, vy=-3, size=5)

            # Checkpoints
            for cp in self.checkpoints:
                cp.update()
                if not cp.activated and cp.rect.colliderect(self.player.rect):
                    cp.activated=True
                    self.checkpoint_pos=(self.player.x, self.player.y)
                    sfx("checkpoint"); SFX_OBJ.flash(C["green"],60)
                    popup.add("CHECKPOINT!", C["green"])

            # Exit kennel
            ptx=int(self.player.x//TILE); pty=int(self.player.y//TILE)
            if 0<=pty<self.rows and 0<=ptx<self.cols:
                if self.tiles[pty][ptx]==T_KENNEL:
                    if self.boss is None or self.boss.defeated:
                        self._level_complete()
                    else:
                        popup.add("DEFEAT THE BOSS FIRST!", C["red"], 90)

            # Camera follow
            ox, oy = SFX_OBJ.get_offset()
            target_cx = self.player.x - W//2
            target_cy = self.player.y - H*0.58
            self.cam_x += (target_cx - self.cam_x)*0.10
            self.cam_y += (target_cy - self.cam_y)*0.10
            self.cam_x = max(0, min(self.cam_x, self.cols*TILE - W))
            self.cam_y = max(0, min(self.cam_y, self.rows*TILE - H))
            self.cam_x += ox; self.cam_y += oy

            # Death / game over
            if self.player.dead:
                self.over_t += 1
                if self.over_t > 100:
                    self.state = self.S_GAME_OVER; self.over_t=0

    def _hazard_cb(self, player):
        r = player.rect
        tx1=max(0,r.left//TILE);  tx2=min(self.cols-1,r.right//TILE)
        ty1=max(0,r.top//TILE);   ty2=min(self.rows-1,r.bottom//TILE)
        for ty2b in range(ty1, ty2+1):
            for tx2b in range(tx1, tx2+1):
                if self.tiles[ty2b][tx2b] in HAZARD:
                    player.hurt(1)
                    return

    def _level_complete(self):
        if self.state != self.S_PLAY: return
        self.state = self.S_LEVEL_WIN; self.win_t=0
        sfx("win"); SFX_OBJ.flash(C["white"],150); SFX_OBJ.shake(15,8)
        for _ in range(10):
            emit_burst(self.player.x+random.randint(-80,80),
                self.player.y+random.randint(-80,0),
                [C["gold"],C["yellow"],C["green"],C["white"]], n=6, vy=-4, size=7)

    def draw(self, surf):
        if self.state == self.S_TITLE:
            self._draw_title(surf)
        elif self.state == self.S_STORY:
            self._draw_story(surf)
        elif self.state in (self.S_PLAY, self.S_LEVEL_WIN, self.S_GAME_OVER, self.S_PAUSE):
            self._draw_game(surf)
            if self.state == self.S_PAUSE:     self._draw_pause(surf)
            elif self.state == self.S_LEVEL_WIN: self._draw_level_win(surf)
            elif self.state == self.S_GAME_OVER: self._draw_game_over(surf)
        elif self.state == self.S_GAME_WIN:
            self._draw_game_win(surf)

        SFX_OBJ.update_draw(surf, self.frame)
        draw_particles(surf, self.cam_x, self.cam_y)
        popup.update_draw(surf)

    def _draw_game(self, surf):
        draw_bg(surf, self.world, self.cam_x, self.cam_y, self.frame)

        # Visible tile range
        s_tx=max(0,int(self.cam_x//TILE))
        e_tx=min(self.cols, s_tx+W//TILE+2)
        s_ty=max(0,int(self.cam_y//TILE))
        e_ty=min(self.rows, s_ty+H//TILE+2)

        for ty2 in range(s_ty, e_ty):
            for tx2 in range(s_tx, e_tx):
                t=self.tiles[ty2][tx2]
                if t!=T_EMPTY:
                    sx=tx2*TILE-int(self.cam_x); sy=ty2*TILE-int(self.cam_y)
                    draw_tile(surf, t, sx, sy, self.frame, tx2, ty2)

        # Moving platforms
        for mp in self.mplatforms: mp.draw(surf, self.cam_x, self.cam_y)

        # Checkpoints
        for cp in self.checkpoints: cp.draw(surf, self.cam_x, self.cam_y)

        # Coins
        for c in self.coins: c.draw(surf, self.cam_x, self.cam_y)

        # Enemies
        for e in self.enemies: e.draw(surf, self.cam_x, self.cam_y, self.frame)

        # Boss
        if self.boss: self.boss.draw(surf, self.cam_x, self.cam_y)

        # Player
        self.player.draw(surf, self.cam_x, self.cam_y)

        # HUD
        draw_hud(surf, self.player, self.data["name"], self.boss, self.checkpoints)

        # Control hints (level 1 only)
        if self.lvl_idx==0 and self.frame<400:
            hints=["← → / WASD : Move","Z / Space : Jump (Double-Jump!)",
                   "X : Bark Attack","C / Shift : Dash (invincible!)"]
            for i,h in enumerate(hints):
                ht=F["tiny"].render(h, True, (200,200,200))
                surf.blit(ht,(10,H-76+i*18))

    def _draw_title(self, surf):
        t=self.title_frame
        # Animated gradient
        for y in range(H):
            r2=y/H
            col=lerpC((90,190,240),(190,240,190),r2)
            shift=int(20*math.sin(t*0.015+r2*2))
            col=(min(255,col[0]+shift),min(255,col[1]),min(255,col[2]))
            pygame.draw.line(surf,col,(0,y),(W,y))

        # Floating bones
        for i in range(16):
            bx=(i*95+int(t*0.6))%(W+120)-60
            by=int(H*0.25+math.sin(t*0.04+i*0.7)*50+i*15)%H
            # Mini bone
            for ex2 in [-8,8]:
                pygame.draw.circle(surf, C["gold"],(bx+ex2,by),6)
                pygame.draw.circle(surf, C["gold"],(bx+ex2,by-10),4)
                pygame.draw.circle(surf, C["gold"],(bx+ex2,by+10),4)
            pygame.draw.rect(surf, C["gold"],(bx-2,by-4,4,8))

        # Paw print trail
        for i in range(6):
            angle=math.radians(t*0.8+i*60)
            px2=W//2+int(math.cos(angle)*180)
            py2=H//2+100+int(math.sin(angle)*60)
            alpha=int(abs(math.sin(angle+t*0.05))*150+40)
            ps=pygame.Surface((30,30),pygame.SRCALPHA)
            pygame.draw.circle(ps,(*C["brown"],alpha),(15,18),9)
            for dxo,dyo in [(-5,-8),(5,-8),(-9,-4),(9,-4)]:
                pygame.draw.circle(ps,(*C["brown"],alpha),(15+dxo,18+dyo),4)
            surf.blit(ps,(px2-15,py2-15))

        # Title text
        ty2=H//2-180+int(math.sin(t*0.035)*10)
        txt(surf,"🐾 YOSHI'S","title",C["gold"],W//2,ty2,anchor="center")
        txt(surf,"ADVENTURE","title",(255,130,30),W//2,ty2+88,anchor="center")
        # Subtitle
        txt(surf,"A TALE OF BONES, COURAGE, AND FETCH","small",C["cream"],W//2,ty2+170,anchor="center")

        # Big dog in center
        draw_dog(surf,W//2,H//2+90,1,"idle",t,size=2.6)

        # Blink prompt
        ba=int(abs(math.sin(t*0.055))*200+55)
        pr=F["med"].render("Press SPACE to Begin!", True, C["white"])
        pr.set_alpha(ba); surf.blit(pr,(W//2-pr.get_width()//2,H-115))

        # Teaser
        txt(surf,"All 8 levels. 2 bosses. 1 brave dog.","small",C["ltgray"],W//2,H-70,anchor="center")
        txt(surf,"← → Move  |  Z Jump  |  X Bark  |  C Dash","tiny",C["gray"],W//2,H-42,anchor="center")

    def _draw_story(self, surf):
        surf.fill(C["shadow"])
        for i in range(0, W, 32): pygame.draw.rect(surf,(35,30,48),(i,0,16,40))
        for i in range(0, W, 32): pygame.draw.rect(surf,(35,30,48),(i,H-40,16,40))

        draw_dog(surf, 210, H//2+60, 1, "idle", self.story_timer, size=2.0)

        # Panel
        pw,ph=700,300
        px2,py2=W//2+60,H//2-ph//2
        pygame.draw.rect(surf,(25,20,38),(px2-pw//2,py2,pw,ph),border_radius=18)
        pygame.draw.rect(surf,C["gold"],   (px2-pw//2,py2,pw,ph),3,border_radius=18)

        if self.story_idx < len(self.story_lines):
            line = self.story_lines[self.story_idx]
            chars = min(len(line), self.story_timer*2)
            displayed = line[:chars]

            # Word-wrap
            words=displayed.split(' '); lines=[]; cur=""
            for w in words:
                test=(cur+" "+w).strip()
                if F["small"].size(test)[0]<pw-60: cur=test
                else: lines.append(cur); cur=w
            lines.append(cur)

            for i,ln in enumerate(lines):
                ts=F["small"].render(ln, True, C["cream"])
                surf.blit(ts,(px2-pw//2+30, py2+30+i*36))

            pg_t=F["tiny"].render(f"{self.story_idx+1}/{len(self.story_lines)}",True,C["gray"])
            surf.blit(pg_t,(px2+pw//2-pg_t.get_width()-12,py2+ph-28))

        txt(surf, self.data["name"], "med", C["gold"], W//2, 55, anchor="center")

        if self.story_timer>25:
            ba=int(abs(math.sin(self.story_timer*0.1))*200+55)
            pr=F["small"].render("Press SPACE to continue ▶", True, C["yellow"])
            pr.set_alpha(ba); surf.blit(pr,(W//2-pr.get_width()//2,H-68))

    def _draw_level_win(self, surf):
        if self.win_t<8: return
        ov=pygame.Surface((W,H),pygame.SRCALPHA)
        ov.fill((0,0,0,min(170,self.win_t*5)))
        surf.blit(ov,(0,0))

        is_boss = self.boss is not None
        msg="BOSS DEFEATED! 🏆" if is_boss else "LEVEL COMPLETE! ✓"
        mcol=C["orange"] if is_boss else C["gold"]
        txt(surf,msg,"big",mcol,W//2,H//2-100,anchor="center")

        # Stats
        stats=[
            f"Bones Collected: {self.player.bones}",
            f"Stars: {self.player.stars}",
            f"Score: {self.player.score}",
        ]
        for i,s in enumerate(stats):
            txt(surf,s,"med",C["white"],W//2,H//2-10+i*46,anchor="center")

        if self.win_t>80:
            ba=int(abs(math.sin(self.win_t*0.07))*200+55)
            next_t=F["small"].render("Press SPACE to continue ▶",True,C["cream"])
            next_t.set_alpha(ba); surf.blit(next_t,(W//2-next_t.get_width()//2,H//2+180))

    def _draw_game_over(self, surf):
        ov=pygame.Surface((W,H),pygame.SRCALPHA)
        ov.fill((80,0,0,min(200,self.over_t*5)))
        surf.blit(ov,(0,0))

        if self.over_t > 20:
            txt(surf,"YOSHI GOT CAUGHT!","big",C["red"],W//2,H//2-90,anchor="center")
            txt(surf,"The Animal Control van takes Yoshi away...","small",C["ltgray"],
                W//2,H//2-30,anchor="center")

        if self.over_t > 50:
            draw_dog(surf, W//2, H//2+100, -1, "hurt", self.over_t, size=2.0)
            txt(surf,"Press SPACE to try again (from checkpoint)","small",
                C["white"],W//2,H//2+150,anchor="center")
            txt(surf,f"(-500 points)","tiny",C["gray"],W//2,H//2+175,anchor="center")

    def _draw_pause(self, surf):
        ov=pygame.Surface((W,H),pygame.SRCALPHA)
        ov.fill((0,0,0,150))
        surf.blit(ov,(0,0))
        txt(surf,"PAUSED","big",C["white"],W//2,H//2-100,anchor="center")

        options=[("ESC – Resume","white"),("R – Restart Level","cream")]
        for i,(o,c) in enumerate(options):
            txt(surf,o,"med",C[c],W//2,H//2+i*55,anchor="center")

        ctrl=[("←→ Move","Z Jump","X Bark","C Dash"),]
        for i,row in enumerate(ctrl):
            line=" | ".join(row)
            txt(surf,line,"tiny",C["gray"],W//2,H-50+i*20,anchor="center")

    def _draw_game_win(self, surf):
        t=self.frame
        # Explosive color background
        for y in range(H):
            r2=y/H
            c1=lerpC((255,195,0),(255,80,0),r2)
            c2=lerpC((255,80,0),(200,0,100),r2)
            col=lerpC(c1,c2,abs(math.sin(t*0.015+r2)))
            pygame.draw.line(surf,col,(0,y),(W,y))

        # Confetti
        random.seed(t//3)
        for _ in range(60):
            cx2=random.randint(0,W); cy2=random.randint(0,H)
            cc=random.choice([C["gold"],C["red"],C["green"],C["yellow"],C["pink"],C["white"]])
            pygame.draw.rect(surf,cc,(cx2,cy2,6,4))

        # Big jubilant dog
        sc=1.6+0.25*math.sin(t*0.12)
        draw_dog(surf, W//2, H//2+90, 1, "attack", t, size=sc)

        # Fireworks
        for i in range(3):
            fx=int(W*(0.2+i*0.3))+int(math.sin(t*0.04+i)*80)
            fy=int(H*0.25+math.cos(t*0.03+i)*40)
            r2=int(abs(math.sin(t*0.06+i*2))*8)
            for a2 in range(0,360,30):
                ex2=fx+int(math.cos(math.radians(a2))*r2*6)
                ey2=fy+int(math.sin(math.radians(a2))*r2*6)
                col2=[C["gold"],C["red"],C["yellow"]][i]
                pygame.draw.circle(surf,col2,(ex2,ey2),max(1,r2//2))

        txt(surf,"🏆 VICTORY! 🏆","title",C["gold"],W//2,H//2-250,anchor="center")
        txt(surf,"Yoshi DEFEATED Officer Barksworth!","big",C["white"],W//2,H//2-155,anchor="center")
        txt(surf,"ALL dogs have been FREED!","med",C["green"],W//2,H//2-105,anchor="center")
        txt(surf,"The city is SAFE and the bones are HOME!","small",C["cream"],W//2,H//2-65,anchor="center")

        lines=[
            f"Final Score:  {self.player.score}",
            f"Bones: {self.player.bones}  |  Stars: {self.player.stars}",
        ]
        for i,l in enumerate(lines):
            txt(surf,l,"med",C["white"],W//2,H//2+150+i*46,anchor="center")

        ba=int(abs(math.sin(t*0.055))*200+55)
        pr=F["med"].render("Press SPACE to play again",True,C["white"])
        pr.set_alpha(ba); surf.blit(pr,(W//2-pr.get_width()//2,H-70))


# ══════════════════════════════════════════════════════════════
#  MAIN
# ══════════════════════════════════════════════════════════════
def main():
    game = Game()
    running = True
    while running:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            game.handle_event(event)
        game.update()
        game.draw(screen)
        pygame.display.flip()
        clock.tick(FPS)

    pygame.quit()
    sys.exit()

if __name__ == "__main__":
    main()
