# JLCPCB sipariş dosyaları: MS51 kartı (Rev E)

Bu klasördeki dosyalar `../kicad/uretim.py` ile KiCad PCB dosyasından üretilir. Elle düzenlemeyin.

| Dosya | Ne için |
|---|---|
| `ms51_kart-gerber.zip` | PCB siparişi: Gerber ve delik dosyaları |
| `jlcpcb-bom.csv` | Dizgi (SMT montaj) için BOM: 19 satır, 34 SMD parça, LCSC kodlarıyla |
| `jlcpcb-cpl.csv` | Dizgi için parça konumları ve açıları |
| `delikli-parcalar.csv` | Elle lehimlenecek parçalar: pin header'lar ve JP1'in jumper kapağı |
| `takilmaz.csv` | Varsayılan montajda boş kalanlar: Y1, C8, C9. Yalnızca U2 yerine CH340G takılırsa elle lehimlenir |
| `gerber/` | Zip'in açılmış hâli |

## PCB siparişi

1. jlcpcb.com > **Order Now** > `ms51_kart-gerber.zip` dosyasını yükleyin. Kart 84 x 50 mm, 2 katman olarak algılanır.
2. Varsayılan seçenekler uygundur: FR-4, 1.6 mm, 1 oz, HASL.
3. Kartta 0.2 mm'nin altında aralık ya da 0.3 mm'nin altında delik yok. En ucuz standart üretim yeterli.

## Dizgi (önerilir)

MCU, 0.8 mm adımlı LQFP-32 kılıfında. Havyayla lehimlenebilir ama ilk kez yapacak biri için zor. Bu yüzden SMD parçaları JLCPCB'ye lehimletmek önerilir.

1. **PCB Assembly**'yi seçin, montaj tarafı **Top**. BOM olarak `jlcpcb-bom.csv`, CPL olarak `jlcpcb-cpl.csv` dosyasını yükleyin.
2. **Açıları önizlemede kontrol edin.** Özellikle şunlara bakın:
   - **U1 (LQFP-32):** 1. pin noktası serigrafideki üçgenle aynı köşede olmalı.
   - **U2 (SOP-16)**
   - **U3 (SOT-23-6)**
   - **LED'lerin kutbu**
   - **J1 (USB-C)**
   - **Y2 (24 MHz kristal, 3225):** 1. pad (XIN) MCU'ya bakan sol alt köşede olmalı
3. **Stok:** 17 Kasım'da 100 nF (C14663), 1k (C21190) ve yeşil LED (C72043) LCSC'de stokta değildi. JLCPCB'nin önerdiği muadilleri seçebilirsiniz; aynı kılıfta herhangi bir 100 nF, 1k ve 0603 LED olur. Rev C'de eklenenlerin (18 pF C1647, 100k C25803, 100 Ω C22775, 1 µF C15849) ve Rev E'nin kristalinin (Abracon ABM8AIG-24.000MHZ-12-2Z-T3, C5565082) LCSC stoğu kontrol edilmedi; kristal DigiKey'de stokta (535-13392-1-ND). Kristal yerine 24 MHz, 12 pF yüklü, pin 1-3 kristal / 2-4 GND dizilimli başka bir 3225 kristal olabilir; yük kapasitesi farklıysa C10/C11 = 2 × (CL − 3 pF).
4. **JLCPCB çipleri programlamaz.** Kart elinize bootloader'sız gelir. Her karta bir kez Nu-Link ile bootloader yüklenir; bkz. `../BENIOKU.md`.

## Elle lehimlenecekler

2 adet 1x40 pin header kesilerek şunlar elde edilir:
- 3 adet 1x10: J2 (P0), J3 (P1), J4 (P3)
- 1 adet 1x8: J5 (P2)
- 1 adet 1x5: J6 (ICP)
- 1 adet 1x2: JP1 (LED jumper'ı, Rev D). Üstüne bir 2.54 mm jumper kapağı takılır; takılı değilse L LED'i yanmaz.

**CH340G seçeneği:** U2'ye CH340C yerine CH340G takılacaksa dizgide U2'yi BOM'dan çıkarın (ya da boş bırakın) ve şunları elle lehimleyin (`takilmaz.csv`):
- CH340G (U2, SOP-16)
- 12 MHz kristal (Y1, HC-49S, delikli)
- 2 × 22 pF (C8, C9, 0603)
