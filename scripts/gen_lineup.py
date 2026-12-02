"""하이라이트를 축구 선발 명단(4-3-3) 그림으로 그린다."""
import sys

W, H = 900, 1040
PLAYERS = [  # 등번호, 얼굴 파일, x, y, 이름, 한 줄
    (22, "isco", 190, 215, "앱 출시", "Android · iOS 스토어 출시"),
    (9, "benzema", 450, 180, "오토차징", "차량 연결만으로 인증·충전"),
    (7, "ronaldo", 710, 215, "OCPP 통신 서버", "1.6 국제 인증 통과 · 2.0.1"),
    (8, "kroos", 200, 450, "코인 거래소", "주문·체결·시세 서버"),
    (10, "modric", 450, 395, "충전 관제 CSMS", "운영 콘솔 · API · 원격 제어"),
    (14, "casemiro", 700, 450, "지갑·오프라인 결제", "QR · NFC · BLE 결제·정산"),
    (12, "marcelo", 160, 690, "결제 PG 모듈", "카드 연동 · 지급·매입·정산"),
    (4, "ramos", 350, 735, "MSA 전환", "서비스별 DB · 이벤트 구조"),
    (5, "varane", 550, 735, "원장 설계", "복식 분개 · 단일 기록 경로"),
    (2, "carvajal", 740, 690, "ERP 전환", "무중단 이관 · 업무별 분리"),
    (1, "casillas", 450, 900, "배포·관측", "CI 3단계 · 지표·로그·백업"),
]
GOLD, FONT = "#d4af37", "-apple-system,Segoe UI,Apple SD Gothic Neo,Malgun Gothic,Helvetica,Arial,sans-serif"


def pitch():
    out = [f'<rect width="{W}" height="{H}" rx="18" fill="#0b1f14"/>']
    x0, y0, w, h = 40, 90, W - 80, H - 130
    for i in range(10):                                   # 잔디 줄무늬
        out.append(f'<rect x="{x0}" y="{y0 + i*h/10:.1f}" width="{w}" height="{h/10:.1f}" fill="{"#1f7a3d" if i % 2 else "#23863f"}"/>')
    line = 'fill="none" stroke="#ffffff" stroke-opacity="0.75" stroke-width="3"'
    cx, cy = W / 2, y0 + h / 2
    out += [f'<rect x="{x0}" y="{y0}" width="{w}" height="{h}" {line}/>',
            f'<line x1="{x0}" y1="{cy}" x2="{x0+w}" y2="{cy}" stroke="#fff" stroke-opacity="0.75" stroke-width="3"/>',
            f'<circle cx="{cx}" cy="{cy}" r="78" {line}/>', f'<circle cx="{cx}" cy="{cy}" r="5" fill="#fff" fill-opacity="0.75"/>']
    for top in (True, False):                             # 벌칙 구역
        by = y0 if top else y0 + h - 130
        sy = y0 if top else y0 + h - 50
        out += [f'<rect x="{cx-200}" y="{by}" width="400" height="130" {line}/>',
                f'<rect x="{cx-90}" y="{sy}" width="180" height="50" {line}/>']
    return "".join(out)


def head(key):
    import base64, os
    here = os.path.dirname(os.path.abspath(__file__))
    return base64.b64encode(open(os.path.join(here, "..", "assets", "heads", key + ".jpg"), "rb").read()).decode()


def player(no, key, x, y, name, sub):
    star = no == 7
    ring = GOLD if star else "#ffffff"
    r = 38 if star else 34
    lw = max(len(name) * 15.5, len(sub) * 9.6) + 26
    return (f'<ellipse cx="{x}" cy="{y+r+6}" rx="28" ry="7" fill="#000" fill-opacity="0.28"/>'
            f'<clipPath id="c{no}"><circle cx="{x}" cy="{y}" r="{r}"/></clipPath>'
            f'<image href="data:image/jpeg;base64,{head(key)}" x="{x-r}" y="{y-r}" width="{2*r}" height="{2*r}" clip-path="url(#c{no})" preserveAspectRatio="xMidYMid slice"/>'
            f'<circle cx="{x}" cy="{y}" r="{r}" fill="none" stroke="{ring}" stroke-width="{5 if star else 3}"/>'
            f'<circle cx="{x+r-6}" cy="{y+r-8}" r="14" fill="{GOLD if star else "#fdfdfd"}" stroke="#0b1f14" stroke-width="2"/>'
            f'<text x="{x+r-6}" y="{y+r-3}" text-anchor="middle" font-family="{FONT}" font-size="14" font-weight="800" fill="#0b1f14">{no}</text>'
            f'<rect x="{x-lw/2:.0f}" y="{y+r+10}" width="{lw:.0f}" height="54" rx="9" fill="#06120b" fill-opacity="0.82" stroke="{ring}" stroke-opacity="{0.9 if star else 0.25}"/>'
            f'<text x="{x}" y="{y+r+33}" text-anchor="middle" font-family="{FONT}" font-size="17" font-weight="700" fill="{GOLD if star else "#fff"}">{name}</text>'
            f'<text x="{x}" y="{y+r+54}" text-anchor="middle" font-family="{FONT}" font-size="12.5" fill="#cfe3d5">{sub}</text>')


svg = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}">{pitch()}'
       f'<text x="48" y="58" font-family="{FONT}" font-size="30" font-weight="800" fill="#fff">주요 성과</text>'
       f'<text x="190" y="58" font-family="{FONT}" font-size="16" fill="{GOLD}">4-3-3</text>'
       f'<text x="{W-48}" y="58" text-anchor="end" font-family="{FONT}" font-size="15" fill="#9fb8a6">공격 ↑</text>'
       + "".join(player(*p) for p in PLAYERS) + "</svg>")
open(sys.argv[1], "w").write(svg)
print("players", len(PLAYERS))
