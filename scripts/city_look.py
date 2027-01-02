"""The look of the city pages (voda, transport, robota, vyplaty, telefony, oholoshennia, misto): the skyline in the header, the seven tiles
of the menu, the styles and the small scripts. The words and the data are in city_pages.py and misto.py.

Rules: no toy pictures (the owner, 31.12): one realistic skyline and line icons; night in the dark theme and day in the light one. Everything opens and reads without JavaScript: controls that need it are `hidden` until the script runs."""
import html
import json
import pathlib
import re

ROOT = pathlib.Path(__file__).resolve().parent.parent

PAGES = [("svitlo", "Світло"), ("voda", "Вода"), ("transport", "Транспорт"), ("robota", "Робота"), ("vyplaty", "Виплати"), ("haz", "Газ"), ("teplo", "Опалення"), ("lift", "Ліфт"), ("taryfy", "Тарифи"), ("telefony", "Телефони"), ("oholoshennia", "Оголошення"), ("retsepty", "Рецепти")]
MENU = PAGES + [("kalendar", "Календар"), ("misto", "Історії")]      # kalendar.html is made by its own script (kalendar.py)
ICONS = {
    "cherha": '<circle cx="12" cy="12" r="9"/><path d="M12 7v5l3.5 2"/>',
    "palne": '<path d="M14 13h2a2 2 0 0 1 2 2v2a2 2 0 0 0 4 0v-7a2 2 0 0 0-.59-1.42L18 5M14 21V5a2 2 0 0 0-2-2H5a2 2 0 0 0-2 2v16M2 21h13M3 9h11"/>',
    "svitlo": '<path d="M9 18h6M10 21h4M8 14.500a6 6 0 1 1 8 0c-.7.7-1 1.500-1 2.500H9c0-1-.3-1.800-1-2.500z" fill="#fff" fill-opacity=".25"/>',
    "lift": '<rect x="4" y="3" width="16" height="18" rx="2.500" fill="#fff" fill-opacity=".25"/><path d="M12 3v18M7 13l1.500 2L10 13M14 11l1.500-2L17 11"/>',
    "voda": '<path d="M12 3s6.5 6.8 6.5 11.3a6.5 6.5 0 0 1-13 0C5.500 9.800 12 3 12 3z" fill="#fff" fill-opacity=".25"/><path d="M9 14.500a3 3 0 0 0 3 3"/>',
    "transport": '<rect x="4" y="4" width="16" height="13" rx="3" fill="#fff" fill-opacity=".25"/><path d="M4 11h16M12 4v7M7 17v2.500M17 17v2.500M7.500 14h.01M16.500 14h.01"/>',
    "robota": '<rect x="3" y="8" width="18" height="12" rx="2.500" fill="#fff" fill-opacity=".25"/><path d="M8.500 8V6a2 2 0 0 1 2-2h3a2 2 0 0 1 2 2v2M3 13h18M12 12v2.500"/>',
    "vyplaty": '<rect x="2.500" y="6" width="19" height="12" rx="2.500" fill="#fff" fill-opacity=".25"/><circle cx="12" cy="12" r="2.800"/><path d="M6 12h.01M18 12h.01"/>',
    "haz": '<path d="M12 3q1 4 4 6.500t3 5.500a7 7 0 0 1-14 0 5 5 0 0 1 1-3 2.500 2.500 0 0 0 5 0c0-2-1.500-3-1.500-5q0-2 2.500-4z" fill="#fff" fill-opacity=".25"/>',
    "teplo": '<path d="M14 14.500V5a2 2 0 0 0-4 0v9.500a4 4 0 1 0 4 0z" fill="#fff" fill-opacity=".25"/><path d="M12 9v8M18 5h2M18 9h2"/>',
    "taryfy": '<path d="M6 3h12v18l-3-2-3 2-3-2-3 2z" fill="#fff" fill-opacity=".25"/><path d="M9.500 8h5M9.500 12h5"/>',
    "telefony": '<path d="M7.200 3.500 9.800 8 7.700 10.200a13 13 0 0 0 6.100 6.100L16 14.200l4.500 2.600c-.2 2.300-1.700 3.900-4 3.700C9.600 19.900 4.100 14.400 3.500 7.500c-.2-2.300 1.400-3.800 3.700-4z" fill="#fff" fill-opacity=".25"/>',
    "oholoshennia": '<path d="M8.500 3h7l-1 6 3.500 4.500H6L9.500 9z" fill="#fff" fill-opacity=".25"/><path d="M12 13.500V21"/>',
    "kalendar": '<rect x="3.500" y="5" width="17" height="16" rx="2.500" fill="#fff" fill-opacity=".25"/><path d="M8 2.500V7M16 2.500V7M3.500 10.500h17M8 14.500h.01M12 14.500h.01M16 14.500h.01M8 17.500h.01M12 17.500h.01"/>',
    "misto": '<path d="M4 9h16L12 4z" fill="#fff" fill-opacity=".25"/><path d="M6 9v9M10 9v9M14 9v9M18 9v9M3 20h18"/>',
    "retsepty": '<path d="M2 12h20"/><path d="M20 12v8a2 2 0 0 1-2 2H6a2 2 0 0 1-2-2v-8"/><path d="m4 8 16-4"/><path d="m8.86 6.78-.45-1.81a2 2 0 0 1 1.45-2.43l1.94-.48a2 2 0 0 1 2.43 1.46l.45 1.8"/>',
}


LINE = {
    "📅": "<path d=\"M8 2v4M16 2v4M3 10h18M5 4h14a2 2 0 0 1 2 2v14a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V6a2 2 0 0 1 2-2z\"/>",
    "🌬": "<path d=\"M12.8 19.6A2 2 0 1 0 14 16H2\"/><path d=\"M17.5 8a2.5 2.5 0 1 1 2 4H2\"/><path d=\"M9.8 4.4A2 2 0 1 1 11 8H2\"/>",
    "🛏": "<path d=\"M2 4v16\"/><path d=\"M2 8h18a2 2 0 0 1 2 2v10\"/><path d=\"M2 17h20\"/><path d=\"M6 8v9\"/>",
    "🪟": "<rect width=\"18\" height=\"18\" x=\"3\" y=\"3\" rx=\"2\"/><path d=\"M3 12h18M12 3v18\"/>",
    "🧥": "<path d=\"M20.38 3.46 16 2a4 4 0 0 1-8 0L3.62 3.46a2 2 0 0 0-1.34 2.230l.58 3.470a1 1 0 0 0 .99.84H6v10c0 1.1.9 2 2 2h8a2 2 0 0 0 2-2V10h2.150a1 1 0 0 0 .99-.84l.58-3.470a2 2 0 0 0-1.34-2.230z\"/>",
    "🐟": "<path d=\"M6.5 12c.94-3.46 4.94-6 8.5-6s6.06 2.54 7 6c-.94 3.47-3.44 6-7 6s-7.56-2.53-8.5-6\"/><path d=\"M18 12v.5\"/><path d=\"M16 17.93a9.77 9.77 0 0 1 0-11.86\"/><path d=\"M7 10.67C7 8 5.58 5.97 2.73 5.5c-1 1.5-1 5 .23 6.5-1.24 1.5-1.24 5-.23 6.5C5.58 18.03 7 16 7 13.33\"/><path d=\"M10.46 7.26C10.2 5.88 9.17 4.24 8 3h5.8a2 2 0 0 1 1.98 1.67l.23 1.4\"/><path d=\"m16.01 17.93-.23 1.4A2 2 0 0 1 13.8 21H9.5a5.96 5.96 0 0 0 1.49-3.98\"/>",
    "🍲": "<path d=\"M11.248 3c.273.1.808.53.747 1.36-.05.83-.938 1.2-.989 2.02-.06.78.333 1.24.727 1.62\"/><path d=\"M16.252 3c.268.1.794.53.745 1.36-.06.83-.923 1.2-.993 2.02-.05.78.338 1.24.725 1.62\"/><path d=\"M19.5 12 22 6\"/><path d=\"M4 12a1 1 0 0 0-.99 1.133A9 9 0 0 0 12 21a9 9 0 0 0 8.99-7.867A1 1 0 0 0 20 12z\"/><path d=\"M6.252 3c.268.1.794.53.745 1.36-.06.83-.923 1.2-.993 2.02-.05.78.338 1.24.735 1.62\"/><path d=\"M7 21h10\"/>",
    "🍴": "<path d=\"M3 2v7c0 1.1.9 2 2 2h4a2 2 0 0 0 2-2V2\"/><path d=\"M7 2v20\"/><path d=\"M21 15V2a5 5 0 0 0-5 5v6c0 1.1.9 2 2 2zm0 0v7\"/>",
    "🥗": "<path d=\"M19.496 12a2.5 2.5 0 0 0 .399-2.214A2 2 0 0 0 20.32 6.5 2 2 0 0 0 19 3a2 2 0 0 0-1.5.68 2 2 0 0 0-3.287.424 2.5 2.5 0 0 0-3.189 2.06A3 3 0 0 0 12 12l4-4\"/><path d=\"M4 12a1 1 0 0 0-.99 1.133A9 9 0 0 0 12 21a9 9 0 0 0 8.99-7.867A1 1 0 0 0 20 12z\"/><path d=\"M7 21h10\"/><path d=\"M9.85 6.907A3.5 3.5 0 0 0 5.05 12\"/>",
    "🥐": "<path d=\"M10.2 18H4.774a1.5 1.5 0 0 1-1.352-.97 11 11 0 0 1 .132-6.487\"/><path d=\"M18 10.2V4.774a1.5 1.5 0 0 0-.97-1.352 11 11 0 0 0-6.486.132\"/><path d=\"M18 5a4 3 0 0 1 4 3 2 2 0 0 1-2 2 10 10 0 0 0-5.139 1.42\"/><path d=\"M5 18a3 4 0 0 0 3 4 2 2 0 0 0 2-2 10 10 0 0 1 1.42-5.14\"/><path d=\"M8.709 2.554a10 10 0 0 0-6.155 6.155 1.5 1.5 0 0 0 .676 1.626l9.807 5.42a2 2 0 0 0 2.718-2.718l-5.42-9.807a1.5 1.5 0 0 0-1.626-.676\"/>",
    "🍰": "<path d=\"M16 13H3\"/><path d=\"M16 17H3\"/><path d=\"m7.2 7.9-3.388 2.5A2 2 0 0 0 3 12.01V20a1 1 0 0 0 1 1h16a1 1 0 0 0 1-1v-8.654c0-2-2.44-6.026-6.44-8.026a1 1 0 0 0-1.082.057L10.4 5.6\"/><circle cx=\"9\" cy=\"7\" r=\"2\"/>",
    "🍉": "<path d=\"M3 9.5a9.2 9.2 0 0 0 18 0z\"/><path d=\"M6.2 9.5a6 6 0 0 0 11.6 0\"/><path d=\"M9.5 12h.01M12 13.5h.01M14.5 12h.01\"/>",
    "⚡": "<path d=\"M15.914 4a1.5 1.5 0 0 0-2.474-1.561l-9 9A1.5 1.5 0 0 0 5.5 14h4.002a.5.5 0 0 1 .471.666L8.086 20a1.5 1.5 0 0 0 2.475 1.56l9-9A1.5 1.5 0 0 0 18.5 10h-3.997a.5.5 0 0 1-.472-.667z\"/>",
    "🚑": "<path d=\"M10 10H6\"/><path d=\"M14 18V6a2 2 0 0 0-2-2H4a2 2 0 0 0-2 2v11a1 1 0 0 0 1 1h2\"/><path d=\"M19 18h2a1 1 0 0 0 1-1v-3.28a1 1 0 0 0-.684-.948l-1.923-.641a1 1 0 0 1-.578-.502l-1.539-3.076A1 1 0 0 0 16.382 8H14\"/><path d=\"M8 8v4\"/><path d=\"M9 18h6\"/><circle cx=\"17\" cy=\"18\" r=\"2\"/><circle cx=\"7\" cy=\"18\" r=\"2\"/>",
    "💧": "<path d=\"M12 22a7 7 0 0 0 7-7c0-2-1-3.9-3-5.5s-3.5-4-4-6.5c-.5 2.5-2 4.9-4 6.5S5 13 5 15a7 7 0 0 0 7 7\"/>",
    "♨": "<path d=\"M11 8c2-3-2-3 0-6\"/><path d=\"M15.5 8c2-3-2-3 0-6\"/><path d=\"M6 10h.01\"/><path d=\"M6 14h.01\"/><path d=\"M10 16v-4\"/><path d=\"M14 16v-4\"/><path d=\"M18 16v-4\"/><path d=\"M20 6a2 2 0 0 1 2 2v10a2 2 0 0 1-2 2H4a2 2 0 0 1-2-2V8a2 2 0 0 1 2-2h3\"/><path d=\"M5 20v2\"/><path d=\"M19 20v2\"/>",
    "🆘": "<path d=\"M7 18v-6a5 5 0 1 1 10 0v6\"/><path d=\"M5 21a1 1 0 0 0 1 1h12a1 1 0 0 0 1-1v-1a2 2 0 0 0-2-2H7a2 2 0 0 0-2 2z\"/><path d=\"M21 12h1\"/><path d=\"M18.5 4.5 18 5\"/><path d=\"M2 12h1\"/><path d=\"M12 2v1\"/><path d=\"m4.929 4.929.707.707\"/><path d=\"M12 12v6\"/>",
    "🚒": "<path d=\"M15 6.5V3a1 1 0 0 0-1-1h-2a1 1 0 0 0-1 1v3.5\"/><path d=\"M9 18h8\"/><path d=\"M18 3h-3\"/><path d=\"M11 3a6 6 0 0 0-6 6v11\"/><path d=\"M5 13h4\"/><path d=\"M17 10a4 4 0 0 0-8 0v10a2 2 0 0 0 2 2h4a2 2 0 0 0 2-2Z\"/>",
    "🚓": "<path d=\"M20 13c0 5-3.5 7.5-7.66 8.95a1 1 0 0 1-.67-.01C7.5 20.5 4 18 4 13V6a1 1 0 0 1 1-1c2 0 4.5-1.2 6.24-2.72a1.17 1.17 0 0 1 1.52 0C14.51 3.81 17 5 19 5a1 1 0 0 1 1 1z\"/>",
    "👃": "<path d=\"M12 3q1 4 4 6.5t3 5.5a1 1 0 0 1-14 0 5 5 0 0 1 1-3 1 1 0 0 0 5 0c0-2-1.5-3-1.5-5q0-2 2.5-4\"/>",
    "🫖": "<path d=\"M5 10h11l1.5 10h-14z\"/><path d=\"M7.500 10a3 3 0 0 1 6 0\"/><path d=\"M10.500 7V4.500\"/><path d=\"M16.500 12c4-1 5 3 1 5\"/>",
    "🧺": "<path d=\"M3 6h3\"/><path d=\"M17 6h.01\"/><rect width=\"18\" height=\"20\" x=\"3\" y=\"2\" rx=\"2\"/><circle cx=\"12\" cy=\"13\" r=\"5\"/><path d=\"M12 18a2.5 2.5 0 0 0 0-5 2.5 2.5 0 0 1 0-5\"/>",
    "📺": "<path d=\"m17 2-5 5-5-5\"/><rect width=\"20\" height=\"15\" x=\"2\" y=\"7\" rx=\"2\"/>",
    "🔆": "<circle cx=\"12\" cy=\"12\" r=\"4\"/><path d=\"M12 2v2M12 20v2M4.900 4.900l1.400 1.400M17.700 17.700l1.400 1.400M2 12h2M20 12h2M6.300 17.700l-1.400 1.400M19.100 4.900l-1.400 1.400\"/>",
    "🔥": "<path d=\"M12 3q1 4 4 6.5t3 5.5a1 1 0 0 1-14 0 5 5 0 0 1 1-3 1 1 0 0 0 5 0c0-2-1.5-3-1.5-5q0-2 2.5-4\"/>",
    "🛗": "<path d=\"m21 16-4 4-4-4\"/><path d=\"M17 20V4\"/><path d=\"m3 8 4-4 4 4\"/><path d=\"M7 4v16\"/>",
    "🔌": "<path d=\"M12 22v-5\"/><path d=\"M15 8V2\"/><path d=\"M17 8a1 1 0 0 1 1 1v4a4 4 0 0 1-4 4h-4a4 4 0 0 1-4-4V9a1 1 0 0 1 1-1z\"/><path d=\"M9 8V2\"/>",
    "🏛": "<path d=\"M10 18v-7\"/><path d=\"M11.119 2.205a2 2 0 0 1 1.762 0l7.84 3.846A.5.5 0 0 1 20.5 7h-17a.5.5 0 0 1-.22-.949z\"/><path d=\"M14 18v-7\"/><path d=\"M18 18v-7\"/><path d=\"M3 22h18\"/><path d=\"M6 18v-7\"/>",
    "🔢": "<path d=\"m12 14 4-4\"/><path d=\"M3.34 19a10 10 0 1 1 17.32 0\"/>",
    "🫙": "<path d=\"M8 2h8\"/><path d=\"M9 2v2.789a4 4 0 0 1-.672 2.219l-.656.984A4 4 0 0 0 7 10.212V20a2 2 0 0 0 2 2h6a2 2 0 0 0 2-2v-9.789a4 4 0 0 0-.672-2.219l-.656-.984A4 4 0 0 1 15 4.788V2\"/><path d=\"M7 15a6.47 6.47 0 0 1 5 0 6.47 6.47 0 0 0 5 0\"/>",
    "🚱": "<path d=\"M18.715 13.186C18.29 11.858 17.384 10.607 16 9.5c-2-1.6-3.5-4-4-6.5a10.7 10.7 0 0 1-.884 2.586\"/><path d=\"m2 2 20 20\"/><path d=\"M8.795 8.797A11 11 0 0 1 8 9.5C6 11.1 5 13 5 15a7 7 0 0 0 13.222 3.208\"/>",
    "🚕": "<path d=\"M10 2h4\"/><path d=\"m21 8-2 2-1.5-3.7A2 2 0 0 0 15.646 5H8.4a2 2 0 0 0-1.903 1.257L5 10 3 8\"/><path d=\"M7 14h.01\"/><path d=\"M17 14h.01\"/><rect width=\"18\" height=\"8\" x=\"3\" y=\"10\" rx=\"2\"/><path d=\"M5 18v2\"/><path d=\"M19 18v2\"/>",
    "🚆": "<path d=\"M8 3.1V7a4 4 0 0 0 8 0V3.1\"/><path d=\"m9 15-1-1\"/><path d=\"m15 15 1-1\"/><path d=\"M9 19c-2.8 0-5-2.2-5-5v-4a8 8 0 0 1 16 0v4c0 2.8-2.2 5-5 5Z\"/><path d=\"m8 19-2 3\"/><path d=\"m16 19 2 3\"/>",
    "🔧": "<path d=\"M14.7 6.3a1 1 0 0 0 0 1.4l1.6 1.6a1 1 0 0 0 1.4 0l3.106-3.105c.32-.322.863-.22.983.218a6 6 0 0 1-8.259 7.057l-7.91 7.91a1 1 0 0 1-2.999-3l7.91-7.91a6 6 0 0 1 7.057-8.259c.438.12.54.662.219.984z\"/>",
    "🚚": "<path d=\"M14 18V6a2 2 0 0 0-2-2H4a2 2 0 0 0-2 2v11a1 1 0 0 0 1 1h2\"/><path d=\"M15 18H9\"/><path d=\"M19 18h2a1 1 0 0 0 1-1v-3.65a1 1 0 0 0-.22-.624l-3.48-4.35A1 1 0 0 0 17.52 8H14\"/><circle cx=\"17\" cy=\"18\" r=\"2\"/><circle cx=\"7\" cy=\"18\" r=\"2\"/>",
    "💼": "<path d=\"M16 20V4a2 2 0 0 0-2-2h-4a2 2 0 0 0-2 2v16\"/><rect width=\"20\" height=\"14\" x=\"2\" y=\"6\" rx=\"2\"/>",
    "🩺": "<path d=\"M11 2v2\"/><path d=\"M5 2v2\"/><path d=\"M5 3H4a2 2 0 0 0-2 2v4a6 6 0 0 0 12 0V5a2 2 0 0 0-2-2h-1\"/><path d=\"M8 15a6 6 0 0 0 12 0v-3\"/><circle cx=\"20\" cy=\"10\" r=\"2\"/>",
    "🧵": "<circle cx=\"6\" cy=\"6\" r=\"3\"/><path d=\"M8.12 8.12 12 12\"/><path d=\"M20 4 8.12 15.88\"/><circle cx=\"6\" cy=\"18\" r=\"3\"/><path d=\"M14.8 14.8 20 20\"/>",
    "🛟": "<circle cx=\"12\" cy=\"12\" r=\"10\"/><path d=\"m4.93 4.93 4.24 4.24\"/><path d=\"m14.83 9.17 4.24-4.24\"/><path d=\"m14.83 14.83 4.24 4.24\"/><path d=\"m9.17 14.83-4.24 4.24\"/><circle cx=\"12\" cy=\"12\" r=\"4\"/>",
    "📋": "<rect width=\"8\" height=\"4\" x=\"8\" y=\"2\" rx=\"1\" ry=\"1\"/><path d=\"M16 4h2a2 2 0 0 1 2 2v14a2 2 0 0 1-2 2H6a2 2 0 0 1-2-2V6a2 2 0 0 1 2-2h2\"/><path d=\"M12 11h4\"/><path d=\"M12 16h4\"/><path d=\"M8 11h.01\"/><path d=\"M8 16h.01\"/>",
    "👵": "<path d=\"M19 7V4a1 1 0 0 0-1-1H5a2 2 0 0 0 0 4h15a1 1 0 0 1 1 1v4h-3a2 2 0 0 0 0 4h3a1 1 0 0 0 1-1v-2a1 1 0 0 0-1-1\"/><path d=\"M3 5v14a2 2 0 0 0 2 2h15a1 1 0 0 0 1-1v-4\"/>",
    "👶": "<path d=\"M10 16c.5.3 1.2.5 2 .5s1.5-.2 2-.5\"/><path d=\"M15 12h.01\"/><path d=\"M19.38 6.813A9 9 0 0 1 20.8 10.2a2 2 0 0 1 0 3.6 9 9 0 0 1-17.6 0 2 2 0 0 1 0-3.6A9 9 0 0 1 12 3c2 0 3.5 1.1 3.5 2.5s-.9 2.5-2 2.5c-.8 0-1.5-.4-1.5-1\"/><path d=\"M9 12h.01\"/>",
    "🏠": "<path d=\"M15 21v-8a1 1 0 0 0-1-1h-4a1 1 0 0 0-1 1v8\"/><path d=\"M3 10a2 2 0 0 1 .709-1.528l7-6a2 2 0 0 1 2.582 0l7 6A2 2 0 0 1 21 10v9a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2z\"/>",
    "🧳": "<path d=\"M6 20a2 2 0 0 1-2-2V8a2 2 0 0 1 2-2h12a2 2 0 0 1 2 2v10a2 2 0 0 1-2 2\"/><path d=\"M8 18V4a2 2 0 0 1 2-2h4a2 2 0 0 1 2 2v14\"/><path d=\"M10 20h4\"/><circle cx=\"16\" cy=\"20\" r=\"2\"/><circle cx=\"8\" cy=\"20\" r=\"2\"/>",
    "🧱": "<rect width=\"18\" height=\"18\" x=\"3\" y=\"3\" rx=\"2\"/><path d=\"M12 9v6\"/><path d=\"M16 15v6\"/><path d=\"M16 3v6\"/><path d=\"M3 15h18\"/><path d=\"M3 9h18\"/><path d=\"M8 15v6\"/><path d=\"M8 3v6\"/>",
    "🪪": "<path d=\"M13 19a4 4 0 0 0-8 0\"/><path d=\"M16 10h2\"/><path d=\"M16 14h2\"/><circle cx=\"9\" cy=\"12\" r=\"3\"/><rect x=\"2\" y=\"5\" width=\"20\" height=\"14\" rx=\"2\"/>",
    "📌": "<path d=\"M12 17v5\"/><path d=\"M9 10.76a2 2 0 0 1-1.11 1.79l-1.78.9A2 2 0 0 0 5 15.24V16a1 1 0 0 0 1 1h12a1 1 0 0 0 1-1v-.76a2 2 0 0 0-1.11-1.79l-1.78-.9A2 2 0 0 1 15 10.76V7a1 1 0 0 1 1-1 2 2 0 0 0 0-4H8a2 2 0 0 0 0 4 1 1 0 0 1 1 1z\"/>",
    "✍": "<path d=\"M13 21h8\"/><path d=\"M21.174 6.812a1 1 0 0 0-3.986-3.987L3.842 16.174a2 2 0 0 0-.5.83l-1.321 4.352a.5.5 0 0 0 .623.622l4.353-1.32a2 2 0 0 0 .83-.497z\"/>",
    "🌤": "<path d=\"M12 2v2\"/><path d=\"m4.93 4.93 1.41 1.41\"/><path d=\"M20 12h2\"/><path d=\"m19.07 4.93-1.41 1.41\"/><path d=\"M15.947 12.65a4 4 0 0 0-5.925-4.128\"/><path d=\"M13 22H7a5 5 0 1 1 4.9-6H13a3 3 0 0 1 0 6\"/>",
    "💵": "<rect width=\"20\" height=\"12\" x=\"2\" y=\"6\" rx=\"2\"/><circle cx=\"12\" cy=\"12\" r=\"2\"/><path d=\"M6 12h.01M18 12h.01\"/>",
    "📦": "<path d=\"M11 21.73a2 2 0 0 0 2 0l7-4A2 2 0 0 0 21 16V8a2 2 0 0 0-1-1.73l-7-4a2 2 0 0 0-2 0l-7 4A2 2 0 0 0 3 8v8a2 2 0 0 0 1 1.73z\"/><path d=\"M12 22V12\"/><polyline points=\"3.29 7 12 12 20.71 7\"/><path d=\"m7.5 4.27 9 5.15\"/>",
    "🔋": "<path d=\"m11 7-3 5h4l-3 5\"/><path d=\"M14.856 6H16a2 2 0 0 1 2 2v8a2 2 0 0 1-2 2h-2.935\"/><path d=\"M22 14v-4\"/><path d=\"M5.14 18H4a2 2 0 0 1-2-2V8a2 2 0 0 1 2-2h2.936\"/>",
    "🧊": "<path d=\"M5 6a4 4 0 0 1 4-4h6a4 4 0 0 1 4 4v14a2 2 0 0 1-2 2H7a2 2 0 0 1-2-2z\"/><path d=\"M5 10h14\"/><path d=\"M15 7v6\"/>",
    "🔦": "<path d=\"M12 13v1\"/><path d=\"M17 2a1 1 0 0 1 1 1v4a3 3 0 0 1-.6 1.8l-.6.8A4 4 0 0 0 16 12v8a2 2 0 0 1-2 2h-4a2 2 0 0 1-2-2v-8a4 4 0 0 0-.8-2.4l-.6-.8A3 3 0 0 1 6 7V3a1 1 0 0 1 1-1z\"/><path d=\"M6 6h12\"/>",
    "⛽": "<path d=\"M14 13h2a2 2 0 0 1 2 2v2a2 2 0 0 0 4 0v-6.998a2 2 0 0 0-.59-1.42L18 5\"/><path d=\"M14 21V5a2 2 0 0 0-2-2H5a2 2 0 0 0-2 2v16\"/><path d=\"M2 21h13\"/><path d=\"M3 9h11\"/>",
    "💡": "<path d=\"M15 14c.2-1 .7-1.7 1.5-2.5 1-.9 1.5-2.2 1.5-3.5A6 6 0 0 0 6 8c0 1 .2 2.2 1.5 3.5.7.7 1.3 1.5 1.5 2.5\"/><path d=\"M9 18h6\"/><path d=\"M10 22h4\"/>",
    "🚰": "<path d=\"M7 16.3c2.2 0 4-1.83 4-4.05 0-1.16-.57-2.26-1.71-3.19S7.29 6.75 7 5.3c-.29 1.45-1.14 2.84-2.29 3.76S3 11.1 3 12.25c0 2.22 1.8 4.05 4 4.05\"/><path d=\"M12.56 6.6A11 11 0 0 0 14 3.02c.5 2.5 2 4.9 4 6.5s3 3.5 3 5.5a6.98 6.98 0 0 1-11.91 4.97\"/>",
    "🟤": "<path d=\"M5.116 4.104A1 1 0 0 1 6.11 3h11.78a1 1 0 0 1 .994 1.105L17.19 20.21A2 2 0 0 1 15.2 22H8.8a2 2 0 0 1-2-1.79z\"/><path d=\"M6 12a5 5 0 0 1 6 0 5 5 0 0 0 6 0\"/>",
    "💻": "<path d=\"M18 5a2 2 0 0 1 2 2v8.526a2 2 0 0 0 .212.897l1.068 2.127a1 1 0 0 1-.9 1.45H3.62a1 1 0 0 1-.9-1.45l1.068-2.127A2 2 0 0 0 4 15.526V7a2 2 0 0 1 2-2z\"/><path d=\"M20.054 15.987H3.946\"/>",
    "✈": "<path d=\"M10.03 15.76a3 3 0 0 0-1.8-1.8l-5.71-2.08a1 1 0 0 1 .1-1.8l17-7a1 1 0 0 1 1.3 1.3l-7 17a1 1 0 0 1-1.86-.04z\"/><path d=\"M20.7 3.3 9.34 14.66\"/>",
    "📞": "<path d=\"M13.832 16.568a1 1 0 0 0 1.213-.303l.355-.465A2 2 0 0 1 17 15h3a2 2 0 0 1 2 2v3a2 2 0 0 1-2 2A18 18 0 0 1 2 4a2 2 0 0 1 2-2h3a2 2 0 0 1 2 2v3a2 2 0 0 1-.8 1.6l-.468.351a1 1 0 0 0-.292 1.233 14 14 0 0 0 6.392 6.384\"/>",
    "❤‍🩹": "<path d=\"M2 9.5a5.5 5.5 0 0 1 9.591-3.676.56.56 0 0 0 .818 0A5.49 5.49 0 0 1 22 9.5c0 2.29-1.5 4-3 5.5l-5.492 5.313a2 2 0 0 1-3 .019L5 15c-1.5-1.5-3-3.2-3-5.5\"/><path d=\"M3.22 13H9.5l.5-1 2 4.5 2-7 1.5 3.5h5.27\"/>",
    "🤝": "<path d=\"m11 17 2 2a1 1 0 1 0 3-3\"/><path d=\"m14 14 2.5 2.5a1 1 0 1 0 3-3l-3.88-3.88a3 3 0 0 0-4.24 0l-.88.88a1 1 0 1 1-3-3l2.81-2.81a5.79 5.79 0 0 1 7.06-.87l.47.28a2 2 0 0 0 1.42.25L21 4\"/><path d=\"m21 3 1 11h-2\"/><path d=\"M3 3 2 14l6.5 6.5a1 1 0 1 0 3-3\"/><path d=\"M3 4h8\"/>",
    "🧣": "<path d=\"m10 20-1.25-2.5L6 18\"/><path d=\"M10 4 8.75 6.5 6 6\"/><path d=\"M10.585 15H10\"/><path d=\"M2 12h6.5L10 9\"/><path d=\"M20 14.54a4 4 0 1 1-4 0V4a2 2 0 0 1 4 0z\"/><path d=\"m4 10 1.5 2L4 14\"/><path d=\"m7 21 3-6-1.5-3\"/><path d=\"m7 3 3 6h2\"/>",
    "📄": "<path d=\"M6 22a2 2 0 0 1-2-2V4a2 2 0 0 1 2-2h8a2.4 2.4 0 0 1 1.704.706l3.588 3.588A2.4 2.4 0 0 1 20 8v12a2 2 0 0 1-2 2z\"/><path d=\"M14 2v5a1 1 0 0 0 1 1h5\"/><path d=\"M10 9H8\"/><path d=\"M16 13H8\"/><path d=\"M16 17H8\"/>",
    "🏥": "<path d=\"M12 7v4\"/><path d=\"M14 21v-3a2 2 0 0 0-4 0v3\"/><path d=\"M14 9h-4\"/><path d=\"M18 11h2a2 2 0 0 1 2 2v6a2 2 0 0 1-2 2H4a2 2 0 0 1-2-2v-9a2 2 0 0 1 2-2h2\"/><path d=\"M18 21V5a2 2 0 0 0-2-2H8a2 2 0 0 0-2 2v16\"/>",
    "💳": "<rect width=\"20\" height=\"14\" x=\"2\" y=\"5\" rx=\"2\"/><line x1=\"2\" x2=\"22\" y1=\"10\" y2=\"10\"/><path d=\"M6 14h2\"/>",
    "📱": "<rect x=\"6\" y=\"2\" width=\"12\" height=\"20\" rx=\"2\" ry=\"2\"/><path d=\"M12 18h.01\"/>",
    "🌐": "<circle cx=\"12\" cy=\"12\" r=\"10\"/><path d=\"M12 2a14.5 14.5 0 0 0 0 20 14.5 14.5 0 0 0 0-20\"/><path d=\"M2 12h20\"/>",
    "🛠": "<path d=\"m15 12-9.373 9.373a1 1 0 0 1-3.001-3L12 9\"/><path d=\"m18 15 4-4\"/><path d=\"m21.5 11.5-1.914-1.914A2 2 0 0 1 19 8.172v-.344a2 2 0 0 0-.586-1.414l-1.657-1.657A6 6 0 0 0 12.516 3H9l1.243 1.243A6 6 0 0 1 12 8.485V10l2 2h1.172a2 2 0 0 1 1.414.586L18.5 14.5\"/>",
    "🎁": "<path d=\"M12 7v14\"/><path d=\"M20 11v8a2 2 0 0 1-2 2H6a2 2 0 0 1-2-2v-8\"/><path d=\"M7.5 7a1 1 0 0 1 0-5A4.8 8 0 0 1 12 7a4.8 8 0 0 1 4.5-5 1 1 0 0 1 0 5\"/><rect x=\"3\" y=\"7\" width=\"18\" height=\"4\" rx=\"1\"/>",
    "🛒": "<path d=\"m2.05 2.05 1.099-.028a1 1 0 0 1 1.008.815l2.69 14.347A1 1 0 0 0 7.83 18H18\"/><path d=\"M4.563 5h16.435a1 1 0 0 1 .981 1.204l-1.026 6.226A2 2 0 0 1 18.962 14H6.25\"/><circle cx=\"18\" cy=\"20\" r=\"2\"/><circle cx=\"8\" cy=\"20\" r=\"2\"/>",
    "💸": "<rect width=\"20\" height=\"12\" x=\"2\" y=\"6\" rx=\"2\"/><circle cx=\"12\" cy=\"12\" r=\"2\"/><path d=\"M6 12h.01M18 12h.01\"/>",
    "🔐": "<rect width=\"18\" height=\"11\" x=\"3\" y=\"11\" rx=\"2\" ry=\"2\"/><path d=\"M7 11V7a5 5 0 0 1 10 0v4\"/>",
    "🚩": "<path d=\"M4 22V4a1 1 0 0 1 .4-.8A6 6 0 0 1 8 2c3 0 5 2 7.333 2q2 0 3.067-.8A1 1 0 0 1 20 4v10a1 1 0 0 1-.4.8A6 6 0 0 1 16 16c-3 0-5-2-8-2a6 6 0 0 0-4 1.528\"/>",
    "🧩": "<path d=\"M15.39 4.39a1 1 0 0 0 1.68-.474 2.5 2.5 0 1 1 3.014 3.015 1 1 0 0 0-.474 1.68l1.683 1.682a2.414 2.414 0 0 1 0 3.414L19.61 15.39a1 1 0 0 1-1.68-.474 2.5 2.5 0 1 0-3.014 3.015 1 1 0 0 1 .474 1.68l-1.683 1.682a2.414 2.414 0 0 1-3.414 0L8.61 19.61a1 1 0 0 0-1.68.474 2.5 2.5 0 1 1-3.014-3.015 1 1 0 0 0 .474-1.68l-1.683-1.682a2.414 2.414 0 0 1 0-3.414L4.39 8.61a1 1 0 0 1 1.68.474 2.5 2.5 0 1 0 3.014-3.015 1 1 0 0 1-.474-1.68l1.683-1.682a2.414 2.414 0 0 1 3.414 0z\"/>",
    "🎲": "<rect width=\"12\" height=\"12\" x=\"2\" y=\"10\" rx=\"2\" ry=\"2\"/><path d=\"m17.92 14 3.5-3.5a2.24 2.24 0 0 0 0-3l-5-4.92a2.24 2.24 0 0 0-3 0L10 6\"/><path d=\"M6 18h.01\"/><path d=\"M10 14h.01\"/><path d=\"M15 6h.01\"/><path d=\"M18 9h.01\"/>",
    "📖": "<path d=\"M12 5v16\"/><path d=\"M20.001 19A2 2 0 0 0 22 17V5a2 2 0 0 0-1.999-2L16 3.002A5 5 0 0 0 12 5a5 5 0 0 0-4-2H4a2 2 0 0 0-2 2v12a2 2 0 0 0 1.999 2H8a5 5 0 0 1 4 2 5 5 0 0 1 4-2z\"/>",
    "🛑": "<path d=\"M12 16h.01\"/><path d=\"M12 8v4\"/><path d=\"M15.312 2a2 2 0 0 1 1.414.586l4.688 4.688A2 2 0 0 1 22 8.688v6.624a2 2 0 0 1-.586 1.414l-4.688 4.688a2 2 0 0 1-1.414.586H8.688a2 2 0 0 1-1.414-.586l-4.688-4.688A2 2 0 0 1 2 15.312V8.688a2 2 0 0 1 .586-1.414l4.688-4.688A2 2 0 0 1 8.688 2z\"/>",
    "⚠": "<path d=\"m21.73 18-8-14a2 2 0 0 0-3.48 0l-8 14A2 2 0 0 0 4 21h16a2 2 0 0 0 1.73-3\"/><path d=\"M12 9v4\"/><path d=\"M12 17h.01\"/>"
    }


def line(page):
    """Line icons (Lucide, ISC license) instead of the coloured emoji in the tiles of a finished page."""
    svg = lambda m: m.group(1) + (f'<svg class="ic" viewBox="0 0 24 24" aria-hidden="true">{LINE[k]}</svg>' if (k := m.group(2).replace("\ufe0f", "")) in LINE else m.group(2)) + "</span>"  # noqa: E731
    return re.sub(r'(<span class="(?:ico|ico th|e)">)([^<]+)</span>', svg, page)


def icon(k):
    return f'<svg class="ic" viewBox="0 0 24 24" aria-hidden="true">{ICONS[k]}</svg>'


def pic(k):
    """The coloured thing on a white circle (scripts/icons.py): the menu and the tiles of the pages"""
    return f'<i><img src="img/i/{k}.svg" alt="" width="32" height="32" loading="lazy"></i>'


def nav(cur=""):
    return '<nav class="city" aria-label="Місто"><a class="k-cherha" href="cherha/">' + pic("cherha") + "Черги</a>" + "".join(
        f'<a class="k-{k}" href="{k}.html"' + (' aria-current="page"' if k == cur else "") + f">{pic(k)}{n}</a>" for k, n in MENU) + f'<a class="k-palne" href="taryfy.html#palne">{pic("palne")}Пальне</a></nav>'      # 16 with «Черги»: 2 × 8 on a phone, 4 × 4 on a computer


# the header of every page: img/skyline-{n,d}.svg (scripts/skyline.js), the same houses as on the main page
SKYLINE = '<div class="skl" aria-hidden="true"></div>'

CSS = """
/* 31.12: сторінки міста з малюнком (scripts/city_look.py) */
:root{--c:#3a5cc7;--c2:#5c80e8;--sk1:#cbe6f9;--sk2:#eef7fd;--hi:#14233a;--far:#b9d2e6;--gr:#8fa5ba;--ge:#dfeaf4;--road:#5b6679;--day:1;--night:0;--beam:0;--riv:#2c74b8;--win:#dff1ff}
:root[data-theme=dark]{--sk1:#0d1230;--sk2:#27315f;--hi:#f6f4ec;--far:#202a52;--gr:#141b38;--ge:#3a4672;--road:#1a2036;--day:0;--night:1;--beam:.16;--riv:#173a70;--win:#ffd977}
@media (prefers-color-scheme:dark){:root:not([data-theme=light]){--sk1:#0d1230;--sk2:#27315f;--hi:#f6f4ec;--far:#202a52;--gr:#141b38;--ge:#3a4672;--road:#1a2036;--day:0;--night:1;--beam:.16;--riv:#173a70;--win:#ffd977}}
.k-voda{--c:#1f6fbd;--c2:#2d8fe0}.k-transport{--c:#1a7a52;--c2:#27a06e}.k-robota{--c:#6249c4;--c2:#8a70ea}.k-vyplaty{--c:#0f757f;--c2:#1a9ea6}.k-telefony{--c:#3a5cc7;--c2:#5c80e8}.k-oholoshennia{--c:#ad3a71;--c2:#d25c95}.k-retsepty{--c:#5b6a1e;--c2:#74852a}.k-haz{--c:#7b4b8a;--c2:#9c68ac}.k-svitlo{--c:#8a5a00;--c2:#b07a10}.k-lift{--c:#b0362f;--c2:#dd5a4c}.k-teplo{--c:#b3470f;--c2:#e0701f}.k-taryfy{--c:#96491a;--c2:#b0602a}.k-misto,.k-arkhiv{--c:#6b4a9e;--c2:#9a72cc}
header{position:relative;overflow:hidden;background:linear-gradient(var(--sk1),var(--sk2) 75%);color:var(--hi);padding:14px 16px 0}
header h1{margin:12px 0 4px}a.back{border-color:var(--hi);color:var(--hi);padding:7px 16px;font-size:16px}
@media (prefers-reduced-motion:no-preference){.off::after{animation-play-state:paused!important}}
nav.city,nav.city:not(.x){grid-template-columns:repeat(3,minmax(0,1fr));gap:8px;margin:14px 0 16px}nav.city a{flex-direction:column;justify-content:center;gap:5px;min-height:78px;padding:9px 2px 8px;font-size:15.500px;line-height:1.2;border-radius:16px}
nav.city i,.ico{display:grid;place-items:center;width:38px;height:38px;border-radius:12px;background:linear-gradient(135deg,var(--c2),var(--c));flex:none;font-style:normal;font-size:21px;line-height:1}
.ic{width:25px;height:25px;fill:none;stroke:#fff;stroke-width:2;stroke-linecap:round;stroke-linejoin:round}
nav a[aria-current]{background:linear-gradient(135deg,var(--c2),var(--c));color:#fff;border-color:transparent}nav.city a[aria-current] i{background:#ffffff33}
/* eight tiles: 3 + 3 + 2 on a phone, 4 + 4 on a computer */
nav.city,nav.city:not(.x){grid-template-columns:repeat(6,minmax(0,1fr))}nav.city a{grid-column:span 2}nav.city a:nth-last-child(2):nth-child(3n+1){grid-column:2/span 2}nav.city a:last-child:nth-child(3n+1){grid-column:3/span 2}@media(min-width:620px){nav.city a{flex-direction:row;gap:10px;min-height:58px}}.k-kalendar{--c:#8a3b2e;--c2:#b8584a}
.lead{position:relative;overflow:hidden;border:0;background:linear-gradient(135deg,var(--c),var(--c2));color:#fff;padding:18px 16px}.lead a:not(.btn){color:#fff}.lead .when{color:#fff}
.k-voda .lead,.k-transport .lead,.k-robota .lead,.k-vyplaty .lead,.k-oholoshennia .lead,.k-retsepty .lead{background:linear-gradient(135deg,var(--c) 45%,var(--c2))}
.lead::after{content:"";position:absolute;right:-50px;top:-60px;width:170px;height:170px;border-radius:50%;box-shadow:0 0 0 18px #ffffff12,0 0 0 40px #ffffff0d;pointer-events:none}
.lead.bad{background:#fff1e2!important;color:#3a2106;border:2px solid #d9822b}.lead.bad .when,.lead.bad a:not(.btn){color:inherit}:root[data-theme=dark] .lead.bad{background:#3a2412!important;color:#ffe9d2}@media (prefers-color-scheme:dark){:root:not([data-theme=light]) .lead.bad{background:#3a2412!important;color:#ffe9d2}}
.lead .big{position:relative}.lead .ico{margin:0 auto 8px;background:#ffffff2e;width:46px;height:46px;font-size:26px}.lead.bad .ico{background:#d9822b}
/* рядок телефону: кругла кнопка, назва, номер */
.tl,article>.tl:first-child,article>.tl:last-child{display:flex;align-items:center;gap:14px;padding:12px 2px;text-align:left;min-height:64px}.tl>span{flex:1;min-width:0}.tl b,.tl small{text-wrap:wrap}.tl b{font-size:19px}
.tl strong{display:block;margin:2px 0 0;min-height:0;border:0;background:none;text-align:left;font-size:21px;max-width:none}.tl strong::before{content:none}
.tl i{flex:none;display:grid;place-items:center;width:50px;height:50px;border-radius:50%;background:linear-gradient(135deg,#2fb573,#1a7f50)}.tl:active i{transform:scale(.93)}article>ul+.tl{padding-top:14px}
/* плитки, фільтри, лічильники */
.g2{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:10px;margin:12px 0}.g3{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:8px;margin:12px 0}@media(min-width:620px){.g2.w4{grid-template-columns:repeat(4,minmax(0,1fr))}}
.box{display:flex;flex-direction:column;align-items:center;gap:8px;padding:14px 8px;border-radius:16px;border:2px solid var(--line);background:var(--card);color:var(--ink);font:inherit;font-size:17px;line-height:1.3;text-decoration:none;text-align:center;overflow-wrap:break-word}.box b{font-size:18px;line-height:1.2}.g3 .box b{font-size:15px}.g3 .box{padding-inline:4px}.box[href]{white-space:normal!important}.big nav.city a{font-size:13.500px!important}.big .g3 .box{font-size:14.500px;padding-inline:2px}.big .g3 .box b{font-size:12.800px}.big .fold>summary{gap:8px}@media(max-width:360px){.g3 .box b{font-size:14px}}.box small{display:block;font-size:15px;color:var(--mute);line-height:1.3}.box .ico{width:46px;height:46px;font-size:25px}
button.box,button.chip{cursor:pointer}.chips{display:flex;flex-wrap:wrap;justify-content:center;gap:8px;margin:12px 0}.chips[hidden],.g2[hidden],.g3[hidden]{display:none}
.chip{min-height:46px;padding:6px 14px;border-radius:999px;border:2px solid var(--line);background:var(--card);color:var(--ink);font:inherit;font-size:17px;font-weight:600;line-height:1.2}.chip small{font-size:15px;opacity:.75}
[aria-pressed=true].chip,[aria-pressed=true].box{background:linear-gradient(135deg,var(--c),var(--c2));border-color:transparent;color:#fff}[aria-pressed=true].box small{color:#fff}
.fold{background:var(--card);border:2px solid var(--line);border-radius:18px;margin:10px 0;padding:0 14px;scroll-margin-top:12px}.fold>summary{display:flex;align-items:center;gap:12px;min-height:66px;padding:10px 0;color:var(--ink);list-style:none;text-align:left}.fold>summary::-webkit-details-marker{display:none}
.fold>summary>span:not(.ico){flex:1;min-width:0;line-height:1.25;font-size:19px}.fold>summary small{display:block;font-size:16px;font-weight:400;color:var(--mute);margin-top:2px}.fold>summary::after{content:"";flex:none;width:34px;height:34px;margin:0 2px;border-radius:50%;background:url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' fill='none' stroke='%23fff' stroke-width='3.4' stroke-linecap='round' stroke-linejoin='round'%3E%3Cpath d='M6 9.500l6 6 6-6'/%3E%3C/svg%3E") 50%/22px no-repeat,linear-gradient(135deg,var(--c2),var(--c));transition:transform .2s}.fold[open]>summary::after{transform:rotate(180deg)}
.fold[open]{border-color:var(--c2)}.fold[open]>summary{border-bottom:1px solid var(--line)}.fold:target{outline:4px solid #ffd21f}.fold>.in{padding:12px 0 14px}.fold>.in>.tl:first-child{border-top:0}.fold>.in>p{margin:0}.fold ul{list-style:none;margin:12px 0 0;padding:0;display:grid;gap:8px}.fold li{padding:10px 12px;border-radius:12px;background:var(--bg);line-height:1.4}.fold ul+.tl{margin-top:8px;border-top:0}
.fold .tag{display:table;margin-top:5px;padding:2px 10px;border-radius:999px;background:linear-gradient(135deg,var(--c),var(--c2));color:#fff;font-size:16px;font-weight:700}.fold .tag.no{background:var(--line);color:var(--ink)}
.find{width:100%;min-height:56px;padding:8px 18px;border-radius:16px;border:2px solid var(--line);background:var(--card);color:var(--ink);font:inherit;text-align:center}.find::placeholder{color:var(--mute);opacity:1}.none{margin:16px 0;color:var(--mute)}
@keyframes up{from{opacity:0;transform:translateY(10px)}}@media (prefers-reduced-motion:no-preference){.fold[open]>.in,.pop{animation:up .25s ease-out}}
.k-oholoshennia :is(.moon,.sun){display:none!important}.lead p+p{margin-top:12px}
.skl{height:100px;margin:12px -16px 0;background:url(img/skyline-d.svg) 50% 100%/auto 100px repeat-x}:root[data-theme=dark] .skl{background-image:url(img/skyline-n.svg)}@media (prefers-color-scheme:dark){:root:not([data-theme=light]) .skl{background-image:url(img/skyline-n.svg)}}:root.xmas .skl{background-image:url(img/skyline-d-ny.svg)}:root.xmas[data-theme=dark] .skl{background-image:url(img/skyline-n-ny.svg)}@media (prefers-color-scheme:dark){:root.xmas:not([data-theme=light]) .skl{background-image:url(img/skyline-n-ny.svg)}}header>.skl{max-width:none;margin-inline:-16px}@media(min-width:700px){.skl{height:132px;background-size:auto 132px}}.ico .ic{width:24px;height:24px}.lead .ico .ic{width:28px;height:28px}.sos .e .ic{width:34px;height:34px}
/* 31.12, власник: «строго отцентровано». Кружок ліворуч, така сама порожня ширина праворуч, підпис рівно посередині */
.tl,article>.tl:first-child,article>.tl:last-child{text-align:center;gap:8px}.tl strong{text-align:center}.tl :is(b,small){text-wrap:balance}.tl::after{content:"";flex:none;width:50px}
.big .tl{flex-direction:column}.big .tl::after{display:none}.big .tl>span{flex:none}
.fold>summary{text-align:center}.fold>summary>span:not(.ico){text-wrap:balance}@media(max-width:370px){.big .g3{grid-template-columns:repeat(2,minmax(0,1fr))}.big .g3>:last-child:nth-child(odd){grid-column:1/-1}.big .g2 .box{padding-inline:3px;font-size:15px}.big .g2 .box small{font-size:13px;overflow-wrap:anywhere}}@media(max-width:420px){.big .g3 .box small{font-size:12.5px}}.fold .tag{margin-inline:auto;border-radius:14px;text-wrap:balance}
.big .fold>summary::after{margin:0}
[hidden]{display:none!important}
"""

# the picture stands still when it is off the screen
OLD_CSS = """h2{margin-top:26px}main{padding-bottom:4px}.end{margin-top:20px;padding-top:0}.end h2,.old-k h2{margin-top:16px}.end p{margin:12px 0 0}.end h2+p{margin-top:0}
body{padding-bottom:calc(66px + env(safe-area-inset-bottom))}.bar{position:fixed;left:0;right:0;bottom:0;z-index:9;display:grid;grid-template-columns:repeat(2,minmax(0,430px));justify-content:center;gap:10px;padding:8px 12px calc(8px + env(safe-area-inset-bottom));background:var(--bg);border-top:2px solid var(--line);transition:transform .25s,visibility .25s}.bar.h{transform:translateY(100%);visibility:hidden}
a.back{display:inline-flex;align-items:center;justify-content:center;gap:9px;min-height:50px;padding:6px 26px;border:0;border-radius:14px;background:#ffd21f;color:#16181f;font-size:19px;font-weight:700;box-shadow:0 3px 0 #b98f00}a.back:active{transform:translateY(2px);box-shadow:none}a.back .ic{width:24px;height:24px;stroke:currentColor;stroke-width:2.4}.bar a:not(.up){background:#ffd21f;border-color:#ffd21f;color:#16181f}
.bar a{display:flex;align-items:center;justify-content:center;gap:8px;min-height:48px;border-radius:14px;border:2px solid var(--line);background:var(--card);color:var(--ink);font-weight:700;font-size:18px;text-decoration:none;white-space:nowrap}.bar .ic{width:22px;height:22px;flex:none;stroke:currentColor}@media(max-width:360px){html.big nav.city a{font-size:11.5px!important}}@media(max-width:420px){.big .bar{padding-inline:6px;gap:6px}.big .bar a{font-size:15px;gap:5px}}
.old-k{scroll-margin-top:40px;margin-top:24px;border-top:2px solid var(--line)}.old-k .pic{position:relative;overflow:hidden;border-radius:16px;border:2px solid var(--line);aspect-ratio:960/614;background:#2b2620}
.old-k .pic img{display:block;width:100%;height:100%;object-fit:contain;transition:transform .9s cubic-bezier(.3,.7,.2,1)}.old-k .name{font-weight:700;color:var(--ink);font-size:22px}.old-k .when{margin:10px 0 0;color:var(--mute)}.old-k .say2{min-height:3em;margin:10px 0 0}
.old-k .zs,.old-k .qs{display:grid;gap:10px;margin-top:12px}.old-k .zs{grid-template-columns:repeat(3,minmax(0,1fr))}.old-k [hidden]{display:none!important}
.old-k .zs button,.old-k .qs button,.old-k .nx{min-height:52px;padding:8px 4px;border-radius:14px;border:2px solid var(--line);background:var(--card);color:var(--ink);font:inherit;font-weight:700;font-size:17px;cursor:pointer;width:100%}
.old-k .zs button[aria-pressed=true]{background:#8a5a22;border-color:#8a5a22;color:#fff}.old-k .card2{background:var(--card);border:2px solid var(--line);border-radius:18px;padding:16px;margin-top:10px}.old-k .card2 h3{margin:0}
.old-k .qs button{background:var(--bg)}.old-k .qs .ok{background:#1f7a4d;border-color:#1f7a4d;color:#fff}.old-k .qs .no{opacity:.55}.old-k .fact{margin:14px 0 0}.old-k .nx{background:#8a5a22;border-color:#8a5a22;color:#fff;margin-top:12px;font-size:19px}.old-k .nx~p{margin:12px 0 0}.old-k .src{font-size:15px;color:var(--mute);margin:6px 0 0}
@media(max-width:350px){.old-k .zs{grid-template-columns:1fr}}@media(max-width:699px){.big .old-k .zs{grid-template-columns:1fr}}@media(min-width:700px){.old-k .qs{grid-template-columns:repeat(3,minmax(0,1fr))}.old-k .pic,.old-k .zs{max-width:720px;margin-inline:auto}}@media (prefers-reduced-motion:reduce){.old-k .pic img{transition:none}}
"""
CSS += OLD_CSS
# 01.01, the owner: «всё внутри как-то скучно и серо»: every tile and every row in a colour of its own, the same six in a row on all the pages
HUES = [("#1f6fbd", "#2d8fe0"), ("#1a7a52", "#27a06e"), ("#a8481a", "#d9702e"), ("#6b4a9e", "#9a72cc"), ("#ad3a71", "#d25c95"), ("#8a5a00", "#b88718")]
CSS += "".join(f":is(.g2,.g3)>.box:nth-child(6n+{i}),.fold:nth-of-type(6n+{i}),.toc>a:nth-of-type(6n+{i}),.chips>.chip:nth-child(6n+{i}),article.j:nth-of-type(6n+{i}){{--c:{a};--c2:{b}}}" for i, (a, b) in enumerate(HUES, 1)) + """
:is(.g2,.g3)>.box{border-width:2px}.box .ico{box-shadow:0 3px 8px #0003}a.box,button.box,.fold>summary,nav.city a,.toc>a,.chip{transition:transform .15s,box-shadow .15s}@media(hover:hover){a.box:hover,button.box:hover,nav.city a:hover,.toc>a:hover,.chip:hover{transform:translateY(-3px);box-shadow:0 6px 14px color-mix(in srgb,var(--c2) 45%,transparent)}}:is(a.box,button.box,.chip):active{transform:scale(.97)}
main>h2:not(.x)::before,main section:not(.try)>h2::before,.try>h2::before{content:"";display:block;width:54px;height:6px;margin:0 auto 9px;border-radius:6px;background:linear-gradient(90deg,var(--c),var(--c2))}
.fold[open]>.in{--line:color-mix(in srgb,var(--c2) 40%,var(--card))}.fold li{background:var(--bg)}
"""
# 01.01, the owner («Чого так некрасиво», «приведи к одному виду»): every page has the ground of the main page, pale blue or dark blue,
# and the same cards; the colour of the section stays in its first card, the icons and the thin lines
# 01.01, the owner: «должно быть парное количество и отцентрировано»: no row with a single thing left, the words in the middle
CSS += """html body nav.city:not(.x):not(.y){grid-template-columns:repeat(2,minmax(0,1fr));gap:8px}html body nav.city a{grid-column:auto!important;flex-direction:row!important;gap:9px!important;min-height:64px!important;padding:6px 8px!important;font-size:16px!important}html body nav.city i{width:42px!important;height:42px!important}
@media(min-width:620px){html body nav.city:not(.x):not(.y){grid-template-columns:repeat(4,minmax(0,1fr))}}
@media(max-width:619px){.chips{display:grid!important;grid-template-columns:repeat(2,minmax(0,1fr))}.chips>.chip{width:auto;justify-content:center;text-align:center}.chips>:first-child:nth-last-child(odd){grid-column:1/-1}}
ol.stp1 li,.msg p{text-align:center}@media(max-width:420px){.big .st3{grid-auto-flow:row!important;grid-template-columns:minmax(0,1fr)!important}}.rs{display:flex!important;flex-wrap:wrap;justify-content:center}
"""
ONE = (":is(.g2,.g3):not(.tar)>.box:not([aria-pressed=true]),.fold,.chip:not([aria-pressed=true]),article.j,main article:not(.lead):not(.note),main .toc>a,#mine,nav.city a:not([aria-current])")
CSS += ":root{--page:#f1f6fd;--box:#fff;--edge:45%}:root[data-theme=dark]{--page:#0c1018;--box:#1b2535;--edge:38%}@media (prefers-color-scheme:dark){:root:not([data-theme=light]){--page:#0c1018;--box:#1b2535;--edge:38%}}\n" + \
    "body{background:var(--page)}" + ONE + "{background:var(--box);border-color:color-mix(in srgb,var(--c2) var(--edge),var(--line))}\n"
# always at hand on a long page: back to the main page and up (31.12, the owner: «нужна кнопка наверх, и непонятно, как на главную вернуться»)
BAR = ('<div class="bar" id="bar"><a href="./"><svg class="ic" viewBox="0 0 24 24" aria-hidden="true"><path d="M3 11l9-8 9 8M5 9.500V21h5v-6h4v6h5V9.500"/></svg>На головну</a>'
       '<a href="#" class="up"><svg class="ic" viewBox="0 0 24 24" aria-hidden="true"><path d="M12 20V5M5 12l7-7 7 7"/></svg>Вгору</a></div>').replace("9.500", "9.5")
# a filled yellow button at the top of every page (31.12, the owner: the white outline did not look like a button)
HOME = '<a class="back" href="./"><svg class="ic" viewBox="0 0 24 24" aria-hidden="true"><path d="M3 11l9-8 9 8M5 9.5V21h5v-6h4v6h5V9.5"/></svg>На головну</a>'
# 01.01.2027: at the bottom of every page, so that nobody takes the site for an official one; the whole text is «Про сайт» on the main page
ABOUT = '<p class="unof">Це неофіційний сайт, його робить один Херсонець у вільний час. Це не ХМВА і не Херсонобленерго. Графік і оголошення беремо з їхніх відкритих джерел. <a href="./#pro-sait">Про сайт</a></p>'
BASE_JS = """(function(){var B=document.getElementById('bar'),bs=function(){B.classList.toggle('h',scrollY<400)};if(B){addEventListener('scroll',bs,{passive:true});bs();B.querySelector('.up').onclick=function(e){e.preventDefault();scrollTo({top:0,behavior:matchMedia('(prefers-reduced-motion:reduce)').matches?'auto':'smooth'})}}
var h=document.querySelector('header');if(h&&'IntersectionObserver'in window)new IntersectionObserver(function(e){h.classList.toggle('off',!e[0].isIntersecting)}).observe(h);
document.querySelectorAll('[data-js]').forEach(function(e){e.hidden=false});
var o=function(){var e=location.hash.length>1&&document.getElementById(decodeURIComponent(location.hash.slice(1)));if(e&&e.tagName=='DETAILS'){e.open=true;e.scrollIntoView()}};addEventListener('hashchange',o);o()})();"""

# ---------- 01.01.2027, the city portal: one menu on all the pages and the drawn cover of the section (img/p, scripts/covers.py) ----------
def top(cur=""):
    """The blue bar at the very top: back to the main page, the main sections on a computer, and «Меню» with all the pages (works without JavaScript)"""
    a = lambda k, n, x="": f'<a class="k-{k}" href="{k}.html"' + (' aria-current="page"' if k == cur else "") + f">{x}{n}</a>"  # noqa: E731
    # 16 in all, so that every row is full (the owner, 1.01: «щоб симетрично»): 2 x 8 on a phone, 4 x 4 on a computer
    b = lambda k, u, n: f'<a class="k-{k}" href="{u}">{pic(k)}{n}</a>'  # noqa: E731
    short = [x for x in MENU if x[0] in ("voda", "transport", "robota", "vyplaty", "telefony", "misto")]
    return (f'<div class="tm" id="tm"><div>{HOME}<nav aria-label="Головні сторінки">' + "".join(a(k, n) for k, n in short) + '</nav><details class="tmm"><summary>Меню</summary><div class="tmp"><div>'
            + "".join([b("cherha", "cherha/", "Черги"), *(a(k, n, f"{pic(k)}") for k, n in MENU), b("palne", "taryfy.html#palne", "Пальне")]) + "</div></div></details></div></div>")


# the pages that have no big card of their own at the top: a name and a line for the card beside the cover
INTRO = {"telefony": ("Натисніть на номер", "Телефон набере його сам. Не знаєте, куди дзвонити? Єдиний номер <a href=\"tel:112\"><b>112</b></a>."),
         "vyplaty": ("Що вам належить?", "Пенсія, субсидія, допомога дітям і переселенцям. Лише з офіційних джерел."),
         "taryfy": ("Скільки за що платимо", "Світло, газ, вода й тепло для населення. Нижче можна порахувати свою суму."),
         "teplo": ("Холодно вдома?", "Виберіть, що сталося, і побачите, що робити й кому дзвонити.")}


def intro(key, body):
    """The cover and the first card of the page as one block: the picture above on a phone, beside on a computer"""
    cov = f'<div class="cov" aria-hidden="true" style="--d:url(img/p/{key}.svg);--n:url(img/p/{key}-n.svg)"></div>'
    m = re.match(r'\s*(<article class="lead(?: hot| bad)?">.*?</article>)', body, re.S)
    if m:
        return f'<div class="intro">{cov}{m.group(1)}</div>' + body[m.end():]
    if key in INTRO:
        t, p = INTRO[key]
        return f'<div class="intro">{cov}<article class="lead"><span class="ico">{icon(key)}</span><b class="big">{t}</b><p>{p}</p></article></div>\n' + body
    return f'<div class="qcov">{cov}{body}</div>'      # «Наш Херсон»: the quiz beside the cover


PORTAL_CSS = """
.tm{position:relative;z-index:30;background:#12355f;color:#fff}.tm>div{display:flex;align-items:center;gap:6px;max-width:1216px;margin:0 auto;min-height:58px;padding:5px 14px;box-sizing:border-box}.tm a:not(.back),.tm summary{color:#fff;text-decoration:none;font-weight:700}
.tm a.back{margin:0 auto 0 0;min-height:44px;padding:5px 16px;font-size:17px;white-space:nowrap}
.tm nav{display:none;margin:0}.tm nav a{padding:10px 11px;border:0;border-radius:12px;background:none;font-size:17px;min-height:0;white-space:nowrap}.tm nav a:hover{background:#ffffff24}.tm nav a[aria-current]{background:#ffffff2e}
.tmm>summary{display:flex;align-items:center;gap:9px;min-height:44px;padding:0 15px;border:2px solid #ffffff8c;border-radius:13px;font-size:18px;list-style:none;cursor:pointer;box-sizing:border-box}.tmm>summary::-webkit-details-marker{display:none}
.tmm>summary::before{content:"";width:19px;height:14px;background:linear-gradient(#fff,#fff) 0 0/100% 2.6px,linear-gradient(#fff,#fff) 0 50%/100% 2.6px,linear-gradient(#fff,#fff) 0 100%/100% 2.6px;background-repeat:no-repeat}.tmm[open]>summary{background:#fff;color:#12355f}.tmm[open]>summary::before{filter:invert(1)}
.k-palne{--c:#4a566e;--c2:#7685a3}.tmp .k-cherha{--c:#8a6a00;--c2:#c29a1c}
.tmp{position:absolute;left:0;right:0;top:100%;max-height:calc(100vh - 70px);overflow:auto;padding:14px;background:#12355f;box-shadow:0 14px 30px #0007}.tmp>div{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:8px;max-width:1188px;margin:0 auto}
.tmp a{display:flex;align-items:center;gap:10px;min-height:54px;padding:6px 10px;border-radius:14px;background:#ffffff1c;font-size:17px;line-height:1.2;text-align:left}.tmp a[aria-current]{background:#ffffff3d}.tmp i{flex:none;display:grid;place-items:center;width:38px;height:38px;border-radius:12px;background:linear-gradient(135deg,var(--c2),var(--c))}
.big .tm a.back{font-size:15px;padding-inline:10px;gap:6px}.big .tmm>summary{font-size:16px;padding-inline:11px}.big .tmp a{font-size:15px;gap:7px;padding-inline:7px}@media(max-width:400px){.tmp a{font-size:15px;gap:7px;padding-inline:7px}.tmp i{width:32px;height:32px}}@media(max-width:420px){.big .tmp>div{grid-template-columns:minmax(0,1fr)}.big .tmp a{font-size:17px}}@media(max-width:340px){nav.city a{font-size:13.5px!important}.big nav.city a{font-size:11px!important}}
header h1{margin-top:2px}.tmm{margin:0}@media(max-width:699px){header>.hsky :is(.sn,.mn){translate:0 -24px}}
.intro{display:grid;margin:16px 0 14px;border-radius:22px;overflow:hidden;border:2px solid color-mix(in srgb,var(--c2) 60%,var(--card));box-shadow:0 4px 14px #1b355a24}.cov{height:clamp(140px,40vw,230px);background:var(--d) 50% 50%/cover}:root[data-theme=dark] .cov{background-image:var(--n)}@media (prefers-color-scheme:dark){:root:not([data-theme=light]) .cov{background-image:var(--n)}}
.intro>.lead{margin:0;border:0;border-radius:0;overflow:visible;padding-top:14px}.intro>.lead::after{display:none}.intro>.lead>.ico{position:relative;margin:-44px auto 8px;border:3px solid #fff;background:linear-gradient(135deg,var(--c2),var(--c))}.intro>.lead.bad>.ico{background:#d9822b}
.qcov .cov{margin-top:16px;border-radius:22px}
@media(min-width:800px){.intro{grid-template-columns:minmax(0,1fr) minmax(0,1fr)}.intro>.cov{height:auto;min-height:250px}.intro>.lead{display:flex;flex-direction:column;justify-content:center;align-items:center;padding:22px 26px}.intro>.lead>*{max-width:100%}.intro>.lead>.ico{margin:0 auto 10px}}
/* computer: the parts of the page stand in two columns, no empty sides (BASE_JS) */
@media(min-width:1100px){.tm{position:sticky;top:0}.tm nav{display:flex}.tmm{margin-left:6px}.tmp>div{grid-template-columns:repeat(4,minmax(0,1fr))}html{scroll-padding-top:72px}:is(.wide,.full) main{max-width:1216px}.duo{display:grid;grid-template-columns:minmax(0,1fr) minmax(0,1fr);gap:0 34px;align-items:start}.part.w{grid-column:1/-1}.part.w :has(>.j){display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:0 18px}.part.w :has(>.j)>:not(.j){grid-column:1/-1}.part.w .j{display:flex;flex-direction:column;justify-content:center}.part.w .j[hidden]{display:none}.full .tab:not([hidden]){display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:0 22px}.full .tab>:not(article){grid-column:1/-1}.full .tab>article{margin-top:0}.full nav.tabs.n4{grid-template-columns:repeat(4,minmax(0,1fr))}.k-arkhiv main{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:0 22px}.k-arkhiv main>:not(article){grid-column:1/-1}.qcov{display:grid;grid-template-columns:minmax(0,1fr) minmax(0,1fr);gap:22px;align-items:stretch}.qcov .cov{height:auto;min-height:250px;margin-bottom:12px}:is(.wide,.full) nav.city{grid-template-columns:repeat(5,minmax(0,1fr))}:is(.wide,.full) nav.city a,:is(.wide,.full) nav.city a:nth-last-child(n):nth-child(n){grid-column:auto;flex-direction:column}.wide .toc{display:flex;gap:8px}.wide .toc>b{display:none}.wide .toc>a{flex:1}}
/* bright tiles, a coloured thing on a white circle (scripts/icons.py); the owner's choice */
.tmp a,nav.city a,nav.city a:not([aria-current]){background:linear-gradient(135deg,var(--c2),var(--c))!important;color:#fff!important;border:0!important}:is(.tmp,nav.city) a[aria-current]{outline:3px solid #ffd23f;outline-offset:-3px}
.tmp i,nav.city i,nav.city a[aria-current] i{background:#fff;border-radius:50%;box-shadow:0 2px 5px #0004}:is(.tmp,nav.city) img{display:block;width:72%;height:72%;margin:auto}nav.city i{width:50px;height:50px}nav.city a{min-height:96px!important}.tmp i{width:42px;height:42px}@media(max-width:400px){.tmp i{width:38px;height:38px}}
.k-cherha{--c:#8a6a00;--c2:#a88212}
"""
CSS += PORTAL_CSS
# 01.01, 21:55, the owner: «все отцентрированы чтобы были»: icon above the word, both in the middle of the tile, at the bottom and in the menu (index.html: the same rules)
TILE = """/* 02.01: some phones paint selected text dark grey: always white on blue */
::selection{background:#1f5fc4;color:#fff}
html body :is(nav.city,.tmp>div) a{flex-direction:column!important;justify-content:center;gap:4px!important;text-align:center;padding:7px 4px!important}html body nav.city a{min-height:78px!important}html body .tmp>div a{min-height:66px;gap:2px!important;padding-block:5px!important;font-size:16px}html body .tmp>div{gap:7px}html body nav.city i{width:42px;height:42px}html body .tmp>div a>i{width:34px;height:34px}
html.big body .tmp>div{grid-template-columns:repeat(2,minmax(0,1fr));gap:5px}html.big body .tmp>div a{min-height:57px;font-size:15px;gap:1px!important;padding-block:3px!important}html.big body .tmp>div a>i{width:31px;height:31px}html.big body .tmp{padding-block:8px}
@media(min-width:1100px){html body .tmp>div,html.big body .tmp>div{grid-template-columns:repeat(4,minmax(0,1fr))}html body .tmp>div a{min-height:78px;font-size:17px}html body .tmp>div a>i{width:42px;height:42px}}
"""
CSS += TILE
# two columns on a computer: every h2 with what follows is a part; the first two stand at the top, the rest go where the columns end most evenly.
# The vacancies take the whole width, two in a row. Once, before the first paint, after the other scripts of the page; a phone is left as it is
DUO_JS = """document.addEventListener('DOMContentLoaded',function(){var M=document.querySelector('main');if(!M||!document.body.classList.contains('wide')||!matchMedia('(min-width:1100px)').matches)return;var P=[],W=[],p=null,e=M.querySelector(':scope>.kn,:scope>h2,:scope>section:not(.end)');
while(e&&!e.matches('nav.city,.end,.unof')){var n=e.nextElementSibling;if(!p||e.matches('h2')||e.matches('section')){p=document.createElement('div');p.className='part';P.push(p)}p.append(e);e=n}
var N=document.createElement('div'),L=document.createElement('div'),R=document.createElement('div');N.className='duo';M.insertBefore(N,e);P=P.filter(function(x){if(!x.querySelector('.j'))return true;x.classList.add('w');N.append(x)});N.append(L,R);P.forEach(function(x){L.append(x)});
var H=P.map(function(x){return x.offsetHeight}),b=null;for(var m=0;m<1<<Math.max(0,P.length-2);m++){var k=m*4+2,d=0;H.forEach(function(h,i){d+=k>>i&1?-h:h});d=Math.abs(d);if(!b||d<b[0])b=[d,k]}
P.forEach(function(x,i){if(b[1]>>i&1)R.append(x)});var t=location.hash.length>1&&document.getElementById(decodeURIComponent(location.hash.slice(1)));if(t)t.scrollIntoView()});
"""
DUO_JS += """(function(){var m=document.querySelector('.tmm');if(!m)return;document.addEventListener('click',function(e){if(m.open&&!m.contains(e.target))m.open=false});document.addEventListener('keydown',function(e){if(e.key=='Escape'&&m.open){m.open=false;m.firstElementChild.focus()}})})();
"""
BASE_JS = DUO_JS + BASE_JS

CALL = '<i><svg class="ic" viewBox="0 0 24 24" aria-hidden="true">' + ICONS["telefony"] + "</svg></i>"

# ---------- «Херсон, яким він був»: an old postcard at the bottom of every page: look closer, guess, the next one ----------
OLD_JS = """(function(){var s=document.getElementById('old-k');if(!s)return;var $=function(q){return s.querySelector(q)},P=JSON.parse($('script').textContent),n=0,L=null;
function z(i){var b=s.querySelectorAll('.zs button'),on=i>=0&&b[i].getAttribute('aria-pressed')!='true',d=P.z[i],im=$('.pic img');b.forEach(function(e,j){e.setAttribute('aria-pressed',on&&j==i)});
if(!on){im.style.transform='';$('.say2').textContent=P.hint;return}var k=d.s,l=function(v){return Math.min(0,Math.max(100-100*k,50-v*k))};im.style.transformOrigin='0 0';var r=P.w/P.h,R=Math.max(1,r),x=50+(d.x-50)*r/R;im.style.transform='translate('+l(x)+'%,'+l(d.y)+'%) scale('+k+')';$('.say2').textContent=d.t}
function q(i){s.querySelectorAll('.qs button').forEach(function(e,j){e.className=j==P.ok?'ok':'no';e.disabled=true});$('.fact').textContent=(i==P.ok?'Правильно! ':'Не вгадали, але тепер знатимете. ')+P.fact;$('.fact').hidden=false}
function draw(){var im=$('.pic img');im.style.transition='none';im.style.transform='';im.src='img/old/'+P.f+'.jpg';$('.pic').style.aspectRatio=Math.max(1,P.w/P.h);im.alt=P.t+'. '+P.when;im.offsetWidth;im.style.transition='';$('.name').textContent=P.t;$('.when').textContent=P.when;$('.say2').textContent=P.hint;$('.card2 h3').textContent=P.q;$('.fact').hidden=true;
$('.src').innerHTML='';[[P.page,'Звідки знімок'],[P.src,'Звідки факт']].forEach(function(x,i){if(i)$('.src').append(' · ');var a=document.createElement('a');a.href=x[0];a.textContent=x[1];$('.src').append(a)});bt()}
function bt(){[['.zs',P.z.map(function(x){return x.b}),z],['.qs',P.a,q]].forEach(function(g){var h=$(g[0]);h.textContent='';g[1].forEach(function(t,i){var b=document.createElement('button');b.type='button';b.textContent=t;if(g[0]=='.zs')b.setAttribute('aria-pressed','false');b.onclick=function(){g[2](i)};h.append(b)})})}
bt();$('.fact').hidden=true;var fo=new URLSearchParams(location.search).get('foto');if(fo&&fo!=P.f)fetch('old-places.json').then(function(r){return r.json()}).then(function(a){var i=a.findIndex(function(x){return x.f==fo});if(i<0)return;var h=P.hint;L=a;n=i;P=a[i];P.hint=h;draw();s.scrollIntoView()}).catch(function(){});
$('.nx').onclick=function(){var go=function(){n=(n+8)%L.length;var h=P.hint;P=L[n];P.hint=h;draw();s.scrollIntoView({behavior:'smooth'})};if(L)return go();fetch('old-places.json').then(function(r){return r.json()}).then(function(a){L=a;n=a.findIndex(function(x){return x.k==P.k});go()}).catch(function(){$('.nx').textContent='Немає інтернету, спробуйте ще раз'})}})();"""


def old_kherson(key, chat):
    p = next(x for x in json.loads((ROOT / "old-places.json").read_text(encoding="utf-8")) if x["k"] == key)
    e = html.escape
    p["hint"] = "Натисніть кнопку, і картинка наблизиться."
    return f"""<section class="old-k" id="old-k"><h2>Херсон, яким він був</h2><p class="name">{e(p["t"])}</p>
<div class="pic" style="aspect-ratio:{max(1, p["w"] / p["h"]):.3f}"><img src="img/old/{p["f"]}.jpg" alt="{e(p["t"])}. {e(p["when"])}" width="{p["w"]}" height="{p["h"]}" loading="lazy"></div>
<p class="when">{e(p["when"])}</p>
<div class="zs" data-js hidden></div><p class="say2" aria-live="polite" data-js hidden>{e(p["hint"])}</p>
<div class="card2"><h3>{e(p["q"])}</h3><div class="qs" data-js hidden></div><p class="fact" aria-live="polite">{e(p["fact"])}</p></div>
<button class="nx" type="button" data-js hidden>Показати інший знімок</button>
<p>А що пам’ятаєте ви? <a href="{e(chat)}">Розкажіть у чаті сусідів</a></p>
<p class="src"><a href="{e(p["page"])}">Звідки знімок</a> · <a href="{e(p["src"])}">Звідки факт</a></p>
<script type="application/json">{json.dumps(p, ensure_ascii=False).replace("<", chr(92) + "u003c")}</script></section>"""


def live(key):
    """The living picture at the very bottom, its own for each page (scripts/live_scenes.js); without JavaScript there is nothing"""
    return f'<p class="fsay" id="fsay" aria-live="polite"></p><div class="fsc" id="fsc" data-s="{key}" aria-hidden="true"></div><script src="city-live.js" defer></script><script src="site.js" defer></script>'
