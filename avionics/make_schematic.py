"""Writes avionics/kicad/parafoil_avionics.kicad_sch (KiCad 7 format) from the connection table below.
Every pin gets a net label, so no wires are needed. Symbols are copied from KiCad's own libraries
and embedded in the file, so the schematic opens without any library setup.
Usage:  python make_schematic.py [path to KiCad symbols folder]
Default folders tried: Linux /usr/share/kicad/symbols, Windows C:/Program Files/KiCad/<7.0|8.0|9.0>/share/kicad/symbols"""
import sys, uuid
from pathlib import Path

HERE = Path(__file__).resolve().parent
CANDIDATES = ["/usr/share/kicad/symbols"] + ["C:/Program Files/KiCad/%s/share/kicad/symbols" % v for v in ("9.0", "8.0", "7.0")]
LIBDIR = Path(sys.argv[1]) if len(sys.argv) > 1 else next(Path(p) for p in CANDIDATES if Path(p).exists())

# (reference, value, library, symbol, [net on pin 1, pin 2, ...], x_mm, y_mm)
PARTS = [
    ("J1", "ESP32 board (16 pins used)", "Connector_Generic", "Conn_01x16",
     ["3V3", "GND", "I2C_SDA", "I2C_SCL", "GPS_RX", "GPS_TX", "BRAKE_L", "BRAKE_R", "BREAKWIRE",
      "VBAT_SENSE", "SPI_SCK", "SPI_MISO", "SPI_MOSI", "SD_CS", "LORA_CS", "5V"], 100, 110),
    ("J2", "IMU + magnetometer (ICM-20948)", "Connector_Generic", "Conn_01x04", ["3V3", "GND", "I2C_SDA", "I2C_SCL"], 200, 60),
    ("J3", "Barometer (BMP390)", "Connector_Generic", "Conn_01x04", ["3V3", "GND", "I2C_SDA", "I2C_SCL"], 200, 90),
    ("J4", "GNSS receiver", "Connector_Generic", "Conn_01x04", ["5V", "GND", "GPS_RX", "GPS_TX"], 200, 120),
    ("J5", "Left brake servo", "Connector_Generic", "Conn_01x03", ["BRAKE_L", "6V_SERVO", "GND"], 200, 150),
    ("J6", "Right brake servo", "Connector_Generic", "Conn_01x03", ["BRAKE_R", "6V_SERVO", "GND"], 200, 175),
    ("J7", "microSD", "Connector_Generic", "Conn_01x06", ["3V3", "GND", "SPI_SCK", "SPI_MISO", "SPI_MOSI", "SD_CS"], 290, 60),
    ("J8", "LoRa radio", "Connector_Generic", "Conn_01x06", ["3V3", "GND", "SPI_SCK", "SPI_MISO", "SPI_MOSI", "LORA_CS"], 290, 100),
    ("J9", "Release breakwire", "Connector_Generic", "Conn_01x02", ["BREAKWIRE", "GND"], 290, 140),
    ("J10", "Battery 3S LiPo", "Connector_Generic", "Conn_01x02", ["VBAT", "GND"], 290, 165),
    ("R1", "100k", "Device", "R", ["VBAT", "VBAT_SENSE"], 40, 70),
    ("R2", "27k", "Device", "R", ["VBAT_SENSE", "GND"], 40, 100),
    ("R3", "4.7k", "Device", "R", ["3V3", "I2C_SDA"], 40, 130),
    ("R4", "4.7k", "Device", "R", ["3V3", "I2C_SCL"], 40, 160),
]
NOTES = [("Concept schematic: connectors stand for modules. Nets are joined by name labels.", 20, 20),
         ("Battery divider: 12.6 V gives 12.6 x 27/127 = 2.68 V at VBAT_SENSE (ADC limit 3.3 V).", 20, 28),
         ("Servo supply 6V_SERVO comes from its own regulator (not drawn). I2C pull-ups only if the breakouts lack them.", 20, 36)]


def block(text, name):
    """Return the '(symbol "name" ...)' block from a KiCad symbol library."""
    start = text.index('(symbol "%s"' % name)
    depth = 0
    for i in range(start, len(text)):
        depth += (text[i] == "(") - (text[i] == ")")
        if depth == 0:
            return text[start:i + 1]


def pins(sym):
    """List of (x, y) pin connection points of the symbol, in symbol coordinates, ordered by pin number."""
    import re
    found = re.findall(r'\(pin \w+ \w+ \(at ([-\d.]+) ([-\d.]+) (\d+)\)[^"]*\(name "[^"]*"[^)]*\)+\s*\(number "(\d+)"', sym, re.S)
    return [(float(x), float(y), int(a)) for x, y, a, n in sorted(found, key=lambda t: int(t[3]))]


def uid():
    return str(uuid.uuid4())


libs, lib_text = {}, {}
for ref, val, lib, name, nets, x, y in PARTS:
    if (lib, name) not in libs:
        text = lib_text.setdefault(lib, (LIBDIR / (lib + ".kicad_sym")).read_text(encoding="utf-8"))
        sym = block(text, name)
        libs[(lib, name)] = sym.replace('(symbol "%s"' % name, '(symbol "%s:%s"' % (lib, name), 1)

root = uid()
out = ['(kicad_sch (version 20230121) (generator eeschema)', '  (uuid %s)' % root, '  (paper "A3")',
       "  (lib_symbols"] + ["    " + s.replace("\n", "\n    ") for s in libs.values()] + ["  )"]
for text, x, y in NOTES:
    out.append('  (text "%s" (at %s %s 0) (effects (font (size 1.8 1.8)) (justify left bottom)) (uuid %s))' % (text, x, y, uid()))
for ref, val, lib, name, nets, x, y in PARTS:
    p = pins(libs[(lib, name)])
    assert len(p) == len(nets), (ref, len(p), len(nets))
    out.append('  (symbol (lib_id "%s:%s") (at %s %s 0) (unit 1) (in_bom yes) (on_board yes) (dnp no) (uuid %s)' % (lib, name, x, y, uid()))
    out.append('    (property "Reference" "%s" (at %s %s 0) (effects (font (size 1.27 1.27)) (justify left)))' % (ref, x + (6 if name == "R" else 3), y - (1.5 if name == "R" else 8)))
    out.append('    (property "Value" "%s" (at %s %s 0) (effects (font (size 1.27 1.27)) (justify left)))' % (val, x + (6 if name == "R" else 3), y + (1.5 if name == "R" else -5.5)))
    out.append('    (property "Footprint" "" (at %s %s 0) (effects (font (size 1.27 1.27)) hide))' % (x, y))
    out.append('    (property "Datasheet" "~" (at %s %s 0) (effects (font (size 1.27 1.27)) hide))' % (x, y))
    for i in range(len(p)):
        out.append('    (pin "%d" (uuid %s))' % (i + 1, uid()))
    out.append('    (instances (project "parafoil_avionics" (path "/%s" (reference "%s") (unit 1))))' % (root, ref))
    out.append("  )")
    for (px, py, ang), net in zip(p, nets):
        lx, ly = round(x + px, 3), round(y - py, 3)           # schematic y runs downwards
        side = {0: (180, "right"), 180: (0, "left"), 90: (270, "left"), 270: (90, "left")}[ang]
        if name == "R":
            side = (0, "left")
        out.append('  (label "%s" (at %s %s %d) (effects (font (size 1.27 1.27)) (justify %s bottom)) (uuid %s))'
                   % (net, lx, ly, side[0], side[1], uid()))
out += ['  (sheet_instances (path "/" (page "1")))', ")"]
dest = HERE / "kicad"
dest.mkdir(exist_ok=True)
(dest / "parafoil_avionics.kicad_sch").write_text("\n".join(out) + "\n", encoding="utf-8")
(dest / "parafoil_avionics.kicad_pro").write_text('{\n  "meta": {"filename": "parafoil_avionics.kicad_pro", "version": 1}\n}\n')
print("wrote", dest / "parafoil_avionics.kicad_sch", "with", len(PARTS), "parts")
