from pathlib import Path

p = Path("v1_installer.exe")
b = p.read_bytes()
for needle in [b"Inno Setup", b"Nullsoft", b"7-Zip", b"IEXPRESS", b"number_fun", b".html", b".cmd", b"PK\x03\x04"]:
    print(needle, b.find(needle))

for enc in ("utf-8", "utf-16le", "gbk"):
    print("\nENC", enc)
    s = b.decode(enc, errors="ignore")
    for line in s.splitlines():
        if any(x in line.lower() for x in ("number_fun", ".html", ".cmd", "setup", "install")):
            print(repr(line[:300]))
