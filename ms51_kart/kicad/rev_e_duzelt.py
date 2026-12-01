"""Rev E: meslektaşın elle düzenlediği v02 kartına uygulanan düzeltmeler (bir kez çalıştırıldı).

v02'de parça yerleşimi ve yollar elle yeniden çizildi (meslektaşın dosyası: v02/ms51_kart_v02.kicad_pcb).
Bu betik o kartın üstüne şunları ekler (KiCad'in Python ortamında, ms51_kart.kicad_pcb üzerinde;
adımlar sırayla ve v02 dosyasının bir kopyasından başlayarak çalıştırılır):

  cp v02/ms51_kart_v02.kicad_pcb ms51_kart.kicad_pcb

  python3 rev_e_duzelt.py baglanti   # eksik bağlantılar, Y2 footprint'i, GND dikişleri
  python3 rev_e_duzelt.py genislet   # yolları sığdığı kadar kalınlaştırır
  python3 rev_e_duzelt.py yazi       # serigrafi yazılarını yeni parça yerlerine taşır

Ayrıntılar fonksiyonların açıklamalarında. Sonra kart KiCad'de elle düzenlenmeye devam eder;
pcb_uret.py ve yol_uret.py artık çalıştırılmaz (kartı baştan üretip bu düzenlemeyi silerler).
"""
import math
import sys

import pcbnew

PCB = 'ms51_kart.kicad_pcb'
mm = pcbnew.FromMM
FP_DIR = '/Applications/KiCad/KiCad.app/Contents/SharedSupport/footprints'


def P(x, y):
    return pcbnew.VECTOR2I(mm(x), mm(y))


def yol(board, net, nokta, katman=pcbnew.F_Cu, gen=0.25):
    n = board.FindNet(net)
    for a, b in zip(nokta, nokta[1:]):
        t = pcbnew.PCB_TRACK(board)
        t.SetStart(P(*a))
        t.SetEnd(P(*b))
        t.SetWidth(mm(gen))
        t.SetLayer(katman)
        t.SetNet(n)
        board.Add(t)


def via(board, net, x, y, cap=0.6, delik=0.3):
    v = pcbnew.PCB_VIA(board)
    v.SetPosition(P(x, y))
    v.SetWidth(mm(cap))
    v.SetDrill(mm(delik))
    v.SetNet(board.FindNet(net))
    board.Add(v)
    return v


def y2_degistir(board):
    """Y2: genel 3225 footprint'i yerine Abracon ABM8AIG (pad'ler 0,05 mm içeride, aynı dizilim)."""
    eski = board.FindFootprintByReference('Y2')
    yeni = pcbnew.FootprintLoad(f'{FP_DIR}/Crystal.pretty', 'Crystal_SMD_Abracon_ABM8AIG-4Pin_3.2x2.5mm')
    yeni.SetFPIDAsString('Crystal:Crystal_SMD_Abracon_ABM8AIG-4Pin_3.2x2.5mm')
    yeni.SetParent(board)
    yeni.SetPosition(eski.GetPosition())
    yeni.SetOrientation(eski.GetOrientation())
    yeni.SetReference('Y2')
    yeni.SetValue(eski.GetValue())
    yeni.SetPath(eski.GetPath())
    yeni.Reference().SetPosition(eski.Reference().GetPosition())
    yeni.Value().SetPosition(eski.Value().GetPosition())
    for ad, deger in (('LCSC', 'C5565082'), ('MPN', 'ABM8AIG-24.000MHZ-12-2Z-T3')):   # şemayla aynı
        if yeni.HasField(ad):
            yeni.SetField(ad, deger)
        else:
            k = pcbnew.PCB_FIELD(yeni, yeni.GetNextFieldOrdinal(), ad)
            k.SetText(deger)
            k.SetVisible(False)
            yeni.Add(k)
    for p in yeni.Pads():
        p.SetNet(eski.FindPadByNumber(p.GetNumber()).GetNet())
    board.Delete(eski)
    board.Add(yeni)


def usb(board):
    """USB-C'nin iki yüzünü birleştirir: v02'de yalnızca A6 (D+) ve A7 (D-) bağlıydı, fiş ters
    takılınca USB çalışmazdı. D- köprüsü soketin altında (B7-A7, F.Cu, Rev D'deki gibi).
    D+ (B6) D-'yi kesmeden geçemediği için B.Cu'dan CH340 tarafındaki D+ yoluna bağlanır
    (iki via). CC2 yolu viaya yer açmak için biraz aşağıdan dolaşır.
    USBLC6'nın 1-6 (D+) ve 3-4 (D-) bacakları içeride bağlı; DRC görsün diye gövde altından
    birleştirilir."""
    # CC2: eski yolu kaldır, yeniden çiz
    for t in list(board.GetTracks()):
        if t.GetNetname() == '/CC2' and t.Type() == pcbnew.PCB_TRACE_T:
            board.Delete(t)
    yol(board, '/CC2', [(48.225, 57.825), (49.15, 57.825), (49.75, 58.425), (50.3, 58.425)])
    # D- köprüsü (soketin altında, solda)
    yol(board, '/USB_DM', [(48.225, 55.325), (47.15, 55.325), (47.15, 56.325), (48.225, 56.325)])
    # D+: B6 -> via -> B.Cu -> via -> CH340 tarafındaki D+ yolu
    yol(board, '/USB_DP', [(48.225, 56.825), (49.1, 56.825), (49.5, 57.25)])
    via(board, '/USB_DP', 49.5, 57.25)
    yol(board, '/USB_DP', [(49.5, 57.25), (50.0, 57.75), (56.7, 57.75), (57.2, 57.25), (57.2, 55.635)],
        katman=pcbnew.B_Cu)
    via(board, '/USB_DP', 57.2, 55.635)
    # USBLC6 gövde altı birleştirmeleri
    yol(board, '/USB_DP', [(51.612, 55.225), (53.888, 55.225)])
    yol(board, '/USB_DM', [(51.612, 57.125), (53.888, 57.125)])


def reset(board):
    """C7 (2) ile R7 (1) arası RST_C bağlantısı v02'de eksikti: otomatik reset çalışmazdı."""
    yol(board, '/RST_C', [(72.05, 50.23), (73.55, 50.23)])


def gnd(board):
    """GND dökümleri: U1'in GND pad'i döküme tam bağlanır (tek termal kolla kalıyordu), kristalin
    GND adası ana döküme bağlanır, ön ve arka döküm dikiş vialarıyla birleştirilir."""
    board.FindFootprintByReference('U1').FindPadByNumber('4').SetLocalZoneConnection(pcbnew.ZONE_CONNECTION_FULL)
    # Kristalin GND adası (Y2 2/4, C10/C11 GND; üstte XIN/XOUT yollarıyla çevrili) hiçbir yere
    # bağlı değildi: yük kondansatörlerinin toprağı MCU'ya ulaşmıyordu. Alt katmandaki kristal
    # dökümünden ana alt döküme kısa bir GND yolu.
    yol(board, '/GND', [(99.7, 52.75), (101.6, 52.75)], katman=pcbnew.B_Cu, gen=0.4)
    for z in board.Zones():
        z.SetIslandRemovalMode(pcbnew.ISLAND_REMOVAL_MODE_NEVER)
    pcbnew.ZONE_FILLER(board).Fill(board.Zones())
    dolgu = {}
    for z in board.Zones():
        for l in z.GetLayerSet().Seq():
            dolgu.setdefault(l, pcbnew.SHAPE_POLY_SET()).BooleanAdd(z.GetFilledPolysList(l))
    alti = [fp.GetCourtyard(pcbnew.F_CrtYd) for fp in board.GetFootprints()
            if not fp.GetFPID().GetLibItemName().wx_str().startswith('PinHeader')]
    # var olan deliklerin (via, delikli pad) kenarından en az 0,5 mm uzak dur
    delikler = [(v.GetPosition(), v.GetDrill() / 2) for v in board.GetTracks() if v.Type() == pcbnew.PCB_VIA_T]
    delikler += [(p.GetPosition(), max(p.GetDrillSize().x, p.GetDrillSize().y) / 2)
                 for fp in board.GetFootprints() for p in fp.Pads() if p.GetDrillSize().x > 0]
    k = board.GetBoardEdgesBoundingBox()
    r = mm(0.35)
    adet = 0
    aralik = mm(3.0)
    y = k.GetY() + mm(2.0)
    while y < k.GetBottom() - mm(1.5):
        x = k.GetX() + mm(2.0)
        while x < k.GetRight() - mm(1.5):
            daire = pcbnew.SHAPE_POLY_SET()
            daire.NewOutline()
            for i in range(16):
                a = 2 * math.pi * i / 16
                daire.Append(int(x + r * math.cos(a)), int(y + r * math.sin(a)))
            nokta = pcbnew.VECTOR2I(int(x), int(y))
            if all(_icinde(daire, d) for d in (dolgu[pcbnew.F_Cu], dolgu[pcbnew.B_Cu])) \
                    and not any(c.Contains(nokta) for c in alti) \
                    and all(math.hypot(x - q.x, y - q.y) >= rq + mm(0.15 + 0.5) for q, rq in delikler):
                v = pcbnew.PCB_VIA(board)
                v.SetPosition(nokta)
                v.SetWidth(mm(0.6))
                v.SetDrill(mm(0.3))
                v.SetNet(board.FindNet('/GND'))
                board.Add(v)
                delikler.append((nokta, mm(0.15)))
                adet += 1
            x += aralik
        y += aralik
    adet += ada_dikisi(board, dolgu, alti, delikler)
    for z in board.Zones():
        z.SetIslandRemovalMode(pcbnew.ISLAND_REMOVAL_MODE_ALWAYS)
    pcbnew.ZONE_FILLER(board).Fill(board.Zones())
    return adet


def ada_dikisi(board, dolgu, alti, delikler):
    """Izgara her adaya denk gelmiyor (ör. kristal altındaki GND adası, MCU çevresi): üst ve alt
    katmandaki her döküm adası çifti üst üste biniyorsa, kesişimlerinde en az bir via olsun."""
    gnd = board.FindNet('/GND')
    def adalar(l):
        out = []
        for z in board.Zones():
            if z.GetLayerSet().Contains(l):
                fp = z.GetFilledPolysList(l)
                for i in range(fp.OutlineCount()):
                    k = pcbnew.SHAPE_POLY_SET()
                    k.AddOutline(fp.Outline(i))
                    for h in range(fp.HoleCount(i)):
                        k.AddHole(fp.Hole(i, h))
                    out.append(k)
        return out
    eklenen = 0
    for ust in adalar(pcbnew.F_Cu):
        for alt in adalar(pcbnew.B_Cu):
            kes = pcbnew.SHAPE_POLY_SET(ust)
            kes.BooleanIntersection(alt)
            if kes.OutlineCount() == 0:
                continue
            vialar = [v for v in board.GetTracks() if v.Type() == pcbnew.PCB_VIA_T
                      and v.GetNetCode() == gnd.GetNetCode() and kes.Contains(v.GetPosition())]
            if vialar:
                continue
            kk = kes.BBox()
            bulundu = False
            y = kk.GetY()
            while y < kk.GetBottom() and not bulundu:
                x = kk.GetX()
                while x < kk.GetRight() and not bulundu:
                    q = pcbnew.VECTOR2I(int(x), int(y))
                    daire = pcbnew.SHAPE_POLY_SET()
                    daire.NewOutline()
                    for j in range(16):
                        a = 2 * math.pi * j / 16
                        daire.Append(int(x + mm(0.35) * math.cos(a)), int(y + mm(0.35) * math.sin(a)))
                    if _icinde(daire, kes) and not any(c.Contains(q) for c in alti) \
                            and all(math.hypot(x - d.x, y - d.y) >= rd + mm(0.65) for d, rd in delikler):
                        v = pcbnew.PCB_VIA(board)
                        v.SetPosition(q)
                        v.SetWidth(mm(0.6))
                        v.SetDrill(mm(0.3))
                        v.SetNet(gnd)
                        board.Add(v)
                        delikler.append((q, mm(0.15)))
                        eklenen += 1
                        bulundu = True
                    x += mm(0.2)
                y += mm(0.2)
    return eklenen


def _icinde(daire, dolgu):
    kalan = pcbnew.SHAPE_POLY_SET(daire)
    kalan.BooleanSubtract(dolgu)
    return kalan.OutlineCount() == 0


def genislet(board):
    """Yolları sığdığı kadar kalınlaştırır (meslektaşın önerisi: yüksek frekans yok, yol
    empedansı önemsiz). Güç netleri 0,8 / 0,6 / 0,5 mm, diğerleri 0,5 / 0,4 / 0,3 mm denenir;
    başka netlere 0,2 mm (+ küçük pay) mesafe kalmıyorsa o segment eski genişliğinde kalır.
    GND yolları döküme gömülü olduğu için dokunulmaz."""
    guc = {'/+5V', '/VBUS'}
    paylar = mm(0.22)
    segler = [t for t in board.GetTracks() if t.Type() == pcbnew.PCB_TRACE_T and t.GetNetname() != '/GND']
    engeller = []
    for fp in board.GetFootprints():
        for p in fp.Pads():
            engeller.append(p)
    sayac = {}
    for t in sorted(segler, key=lambda t: -t.GetLength()):
        adaylar = (0.8, 0.6, 0.5) if t.GetNetname() in guc else (0.5, 0.4, 0.3)
        eski = t.GetWidth()
        for w in adaylar:
            if mm(w) <= eski:
                break
            t.SetWidth(mm(w))
            if not _carpisma(board, t, engeller, paylar):
                sayac[w] = sayac.get(w, 0) + 1
                break
            t.SetWidth(eski)
    return sayac


def _carpisma(board, t, padler, pay):
    net = t.GetNetCode()
    sekil = t.GetEffectiveShape(t.GetLayer())
    kutu = t.GetBoundingBox()
    kutu.Inflate(pay + mm(1))
    for o in board.GetTracks():
        if o is t or o.GetNetCode() == net or not kutu.Intersects(o.GetBoundingBox()):
            continue
        if o.Type() != pcbnew.PCB_VIA_T and o.GetLayer() != t.GetLayer():
            continue
        if o.GetEffectiveShape(t.GetLayer()).Collide(sekil, pay):
            return True
    for p in padler:
        if p.GetNetCode() == net or not p.IsOnLayer(t.GetLayer()) or not kutu.Intersects(p.GetBoundingBox()):
            continue
        if p.GetEffectiveShape(t.GetLayer()).Collide(sekil, pay):
            return True
    # kart kenarı: 0,5 mm (+ pay)
    kenar = board.GetBoardEdgesBoundingBox()
    kenar.Inflate(-mm(0.55) - t.GetWidth() // 2)   # kenar çizgisinin kalınlığı da kutuda
    return not (kenar.Contains(t.GetStart()) and kenar.Contains(t.GetEnd()))


# Serbest yazıların yeni yerleri: v02'de parçalar taşındı ama yazılar eski yerinde kaldı.
# metin: (yeni metin, x, y, boyut)
YAZILAR = {
    'PWR': ('PWR', 76.6, 38.2, 1.0),                    # LED1'in altı
    'RESET': ('RESET', 54.9, 71.5, 1.0),                # SW1'in solu
    'CH340G': ('CH340G', 56.8, 66.8, 1.0),              # Y1/C8/C9'un altı (yalnızca CH340G ile)
    'ICP (Nu-Link)': ('ICP (Nu-Link)', 77.8, 63.8, 1.0),     # J6'nın altı
    '5V DAT CLK RST GND': ('1:5V 2:DAT 3:CLK 4:RST 5:GND', 77.8, 65.3, 0.8),
    'L': ('L', 112.3, 67.6, 1.0),                       # LED2'nin üstü
    'LED': ('LED', 117.2, 67.4, 1.0),                   # JP1'in üstü
    'USER': ('USER', 93.6, 69.7, 1.0),                  # SW2'nin sağı
}
YENI_YAZILAR = [('1', 79.6, 59.8, 0.8)]                 # J6'nın 1. pini (5V)


def yazilar(board):
    for t in board.GetDrawings():
        if isinstance(t, pcbnew.PCB_TEXT) and t.GetText() in YAZILAR:
            metin, x, y, boy = YAZILAR[t.GetText()]
            t.SetText(metin)
            t.SetPosition(P(x, y))
            t.SetTextSize(pcbnew.VECTOR2I(mm(boy), mm(boy)))
            t.SetTextThickness(mm(0.15 if boy >= 1 else 0.12))
    for metin, x, y, boy in YENI_YAZILAR:
        t = pcbnew.PCB_TEXT(board)
        t.SetText(metin)
        t.SetLayer(pcbnew.F_SilkS)
        t.SetPosition(P(x, y))
        t.SetTextSize(pcbnew.VECTOR2I(mm(boy), mm(boy)))
        t.SetTextThickness(mm(0.12))
        board.Add(t)


def _kutu(item, pay=0.0):
    k = item.GetBoundingBox()
    k.Inflate(mm(pay))
    return k


def referanslar(board):
    """Referans yazılarını (R1, C5 ...) pad'lerin, delik ve serigrafi çizgilerinin, başka
    yazıların ve parça gövdelerinin üstüne binmeyecek ilk yere taşır. Çakışmayanlara dokunmaz."""
    kenar = board.GetBoardEdgesBoundingBox()
    kenar.Inflate(-mm(0.6))
    sert = []      # pad, delik, serigrafi çizgisi, serbest yazı
    for fp in board.GetFootprints():
        for p in fp.Pads():
            sert.append(_kutu(p, 0.2))
        for g in fp.GraphicalItems():
            if g.GetLayer() == pcbnew.F_SilkS and g.Type() == pcbnew.PCB_SHAPE_T:
                sert.append(_kutu(g, 0.1))
    for t in board.GetDrawings():
        if isinstance(t, pcbnew.PCB_TEXT) and t.GetLayer() == pcbnew.F_SilkS:
            sert.append(_kutu(t, -0.1))
    govde = {fp.GetReference(): fp.GetCourtyard(pcbnew.F_CrtYd).BBox() for fp in board.GetFootprints()}
    refler = {fp.GetReference(): fp for fp in board.GetFootprints() if fp.Reference().IsVisible()
              and fp.Reference().GetLayer() == pcbnew.F_SilkS}

    def cakisir(ref, k, govde_de=True):
        if not (kenar.Contains(k.GetOrigin()) and kenar.Contains(k.GetEnd())):
            return True
        if any(k.Intersects(o) for o in sert):
            return True
        for r2, f2 in refler.items():
            if r2 != ref and k.Intersects(_kutu(f2.Reference(), -0.1)):
                return True
        if govde_de and any(k.Intersects(g) for r2, g in govde.items() if r2 != ref):
            return True
        return False

    tasinan = []
    for ref in sorted(refler):
        fp = refler[ref]
        t = fp.Reference()
        if not cakisir(ref, _kutu(t, -0.1)):
            continue
        g = govde[ref]
        cx, cy = g.GetCenter().x, g.GetCenter().y
        bulundu = False
        for govde_de in (True, False):
            for boy in (1.0, 0.8):
                t.SetTextSize(pcbnew.VECTOR2I(mm(boy), mm(boy)))
                t.SetTextThickness(mm(0.15 if boy >= 1 else 0.12))
                for aci in (0, 90):
                    t.SetTextAngle(pcbnew.EDA_ANGLE(aci, pcbnew.DEGREES_T))
                    t.SetPosition(pcbnew.VECTOR2I(cx, cy))
                    w, h = _kutu(t, -0.1).GetWidth(), _kutu(t, -0.1).GetHeight()
                    for bosluk in (0.15, 0.6, 1.2, 2.0):
                        b = mm(bosluk)
                        adaylar = [(cx, g.GetTop() - b - h // 2), (cx, g.GetBottom() + b + h // 2),
                                   (g.GetLeft() - b - w // 2, cy), (g.GetRight() + b + w // 2, cy),
                                   (g.GetLeft() - b - w // 2, g.GetTop() - b - h // 2),
                                   (g.GetRight() + b + w // 2, g.GetTop() - b - h // 2),
                                   (g.GetLeft() - b - w // 2, g.GetBottom() + b + h // 2),
                                   (g.GetRight() + b + w // 2, g.GetBottom() + b + h // 2)]
                        for x, y in adaylar:
                            t.SetPosition(pcbnew.VECTOR2I(int(x), int(y)))
                            if not cakisir(ref, _kutu(t, -0.1), govde_de):
                                bulundu = True
                                break
                        if bulundu:
                            break
                    if bulundu:
                        break
                if bulundu:
                    break
            if bulundu:
                break
        tasinan.append(ref if bulundu else ref + '(yer yok)')
    return tasinan


# Yerleştiricinin karıştırdığı sık bölgeler: etiket parçanın hangi yanına, hangi açıyla
# (isteğe bağlı: yazı boyu ve pad'e mesafe, mm)
REF_YAN = {
    'R4': ('ust', 90), 'R5': ('ust', 90), 'C3': ('ust', 90), 'C2': ('ust', 90), 'C1': ('ust', 90),
    'R1': ('sag', 0), 'R2': ('sag', 90), 'C8': ('ust', 0, 0.8, 0.0), 'C9': ('ust', 0, 0.8, 0.0),
    'D1': ('sol', 0), 'R6': ('sol', 0),
}


def referans_yanlari(board, bosluk=0.3, boy=0.8):
    for ref, (yan, aci, *ozel) in REF_YAN.items():
        boy_, bosluk_ = ozel if ozel else (boy, bosluk)
        fp = board.FindFootprintByReference(ref)
        k = None
        for p in fp.Pads():
            pk = p.GetBoundingBox()
            if k is None:
                k = pk
            else:
                k.Merge(pk)
        t = fp.Reference()
        t.SetTextSize(pcbnew.VECTOR2I(mm(boy_), mm(boy_)))
        t.SetTextThickness(mm(0.12 if boy_ >= 0.8 else 0.1))
        t.SetTextAngle(pcbnew.EDA_ANGLE(aci, pcbnew.DEGREES_T))
        t.SetPosition(k.GetCenter())
        tk = _kutu(t, -0.1)
        w, h, b = tk.GetWidth(), tk.GetHeight(), mm(bosluk_)
        cx, cy = k.GetCenter().x, k.GetCenter().y
        x, y = {'ust': (cx, k.GetTop() - b - h // 2), 'alt': (cx, k.GetBottom() + b + h // 2),
                'sol': (k.GetLeft() - b - w // 2, cy), 'sag': (k.GetRight() + b + w // 2, cy)}[yan]
        t.SetPosition(pcbnew.VECTOR2I(int(x), int(y)))


adim = sys.argv[1] if len(sys.argv) > 1 else ''
board = pcbnew.LoadBoard(PCB)
if adim == 'baglanti':
    board.GetTitleBlock().SetRevision('E')
    y2_degistir(board)
    usb(board)
    reset(board)
    n = gnd(board)
    pcbnew.SaveBoard(PCB, board)
    print(f'{PCB}: bağlantılar eklendi, {n} GND dikiş viası')
elif adim == 'genislet':
    s = genislet(board)
    pcbnew.ZONE_FILLER(board).Fill(board.Zones())
    pcbnew.SaveBoard(PCB, board)
    print(f'{PCB}: kalınlaştırılan segmentler {dict(sorted(s.items()))}')
elif adim == 'yazi':
    yazilar(board)
    t = referanslar(board)
    referans_yanlari(board)
    pcbnew.SaveBoard(PCB, board)
    print(f'{PCB}: serbest yazılar taşındı; referanslar: {", ".join(t)}')
else:
    raise SystemExit(__doc__)
