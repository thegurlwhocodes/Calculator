import ast
import json
import math
import operator
import re
from urllib.request import urlopen

import streamlit as st

st.set_page_config(page_title="Soft Calc", layout="centered")

# ------------------------------------------------------------------ THEME ---
st.markdown(
    """
<style>
.stApp { background: #EFE3CC; font-family: Georgia, 'Times New Roman', serif; }
h1, h2, h3, label, p, span, li { color: #4A3426 !important; font-family: Georgia, 'Times New Roman', serif; }
h1 { letter-spacing: 1px; }
.block-container { max-width: 760px; padding-top: 2rem; }

.stTabs [data-baseweb="tab-list"] { gap: 8px; border-bottom: 2px solid #A67C52; }
.stTabs [data-baseweb="tab"] {
    background: #DCC8A4; border-radius: 10px 10px 0 0; padding: 8px 18px; color: #5C4033;
}
.stTabs [aria-selected="true"] { background: #7B4F2E !important; }
.stTabs [aria-selected="true"] p, .stTabs [aria-selected="true"] span { color: #F7EEDC !important; }

div.stButton > button {
    width: 100%; height: 3.4rem; border-radius: 10px; border: 2px solid #8B5E3C;
    background: #D9BF94; color: #4A3426; font-size: 1.27rem; font-weight: 700;
    box-shadow: 0 3px 0 #8B5E3C; transition: all .12s ease;
}
div.stButton > button:hover { background: #E6D0A8; color: #3A2619; border-color: #6F4A2E; }
div.stButton > button:active { background: #B98B5E; transform: translateY(2px); box-shadow: 0 1px 0 #8B5E3C; }

.stTextInput input, .stNumberInput input, div[data-baseweb="select"] > div {
    background: #F7EEDC !important; border-radius: 10px !important; color: #3A2619 !important;
    border: 2px solid #A67C52 !important; font-family: 'Courier New', monospace !important;
}
.display {
    background: #F7EEDC; border: 2px solid #8B5E3C; border-radius: 12px; padding: 18px 22px;
    margin-bottom: 14px; box-shadow: 4px 4px 0 #8B5E3C; text-align: right;
    font-family: 'Courier New', monospace;
}
.display .sub { font-size: 1.05rem; color: #7A5C45; min-height: 1.2rem; }
.card {
    background: #7B4F2E; border: 2px solid #4A3426; border-radius: 12px;
    padding: 22px; text-align: center; margin-top: 12px; box-shadow: 4px 4px 0 #4A3426;
}
.card .big { font-size: 2.2rem; font-weight: 700; color: #F7EEDC; font-family: 'Courier New', monospace; }
.card .small { color: #E3CFAA; font-size: 1rem; }

.stMarkdown p, label p, [data-testid="stWidgetLabel"] p { font-size: 1.1rem !important; }
.stTabs [data-baseweb="tab"] p { font-size: 1.1rem !important; }
.stTextInput input, .stNumberInput input { font-size: 1.1rem !important; }
div[data-baseweb="select"] * { font-size: 1.1rem !important; }
[data-testid="stCaptionContainer"] p { font-size: .96rem !important; }

div.stButton > button p { font-size: inherit !important; }

/* keypad: always keep 6 columns in one row (also on phones) */
.st-key-keypad [data-testid="stHorizontalBlock"] { flex-wrap: nowrap !important; gap: .4rem !important; }
.st-key-keypad [data-testid="stColumn"], .st-key-keypad [data-testid="column"] {
    min-width: 0 !important; width: auto !important; flex: 1 1 0 !important;
}
.st-key-keypad [data-testid="stElementContainer"], .st-key-keypad div.stButton {
    width: 100% !important; min-width: 0 !important;
}
.st-key-keypad div.stButton > button {
    width: 100% !important; padding: 0 !important; min-width: 0 !important;
    white-space: nowrap; font-family: 'Courier New', monospace !important; font-weight: 700;
}

/* phones */
@media (max-width: 640px) {
    .block-container { padding: 1rem .7rem 3rem .7rem !important; }
    h1 { font-size: 1.9rem !important; }
    .stTabs [data-baseweb="tab-list"] { gap: 4px; }
    .stTabs [data-baseweb="tab"] { padding: 6px 12px; }
    .stTabs [data-baseweb="tab"] p { font-size: 1rem !important; }
    .st-key-keypad [data-testid="stHorizontalBlock"] { gap: .3rem !important; }
    .st-key-keypad div.stButton > button {
        height: 3.1rem; font-size: 1rem; border-radius: 8px; box-shadow: 0 2px 0 #8B5E3C;
    }
    .card { padding: 16px; }
    .card .big { font-size: 1.6rem; word-break: break-word; }
    .display { padding: 12px 14px; }
}
</style>
""",
    unsafe_allow_html=True,
)

# --------------------------------------------------------------- CALC CORE ---
BIN_OPS = {
    ast.Add: operator.add, ast.Sub: operator.sub, ast.Mult: operator.mul,
    ast.Div: operator.truediv, ast.Pow: operator.pow, ast.Mod: operator.mod,
}


def make_env(deg: bool, ans: float) -> dict:
    to_r = math.radians if deg else (lambda x: x)
    to_d = math.degrees if deg else (lambda x: x)
    return {
        "sin": lambda x: math.sin(to_r(x)),
        "cos": lambda x: math.cos(to_r(x)),
        "tan": lambda x: math.tan(to_r(x)),
        "asin": lambda x: to_d(math.asin(x)),
        "acos": lambda x: to_d(math.acos(x)),
        "atan": lambda x: to_d(math.atan(x)),
        "sinh": math.sinh, "cosh": math.cosh, "tanh": math.tanh,
        "log": math.log10, "ln": math.log, "sqrt": math.sqrt, "abs": abs,
        "factorial": lambda x: math.factorial(int(x)),
        "pi": math.pi, "e": math.e, "Ans": ans,
    }


def ev(node, env):
    if isinstance(node, ast.Expression):
        return ev(node.body, env)
    if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)):
        return node.value
    if isinstance(node, ast.BinOp) and type(node.op) in BIN_OPS:
        a, b = ev(node.left, env), ev(node.right, env)
        if isinstance(node.op, ast.Pow) and abs(b) > 1000:
            raise ValueError("Power is too large")
        return BIN_OPS[type(node.op)](a, b)
    if isinstance(node, ast.UnaryOp):
        v = ev(node.operand, env)
        if isinstance(node.op, ast.USub):
            return -v
        if isinstance(node.op, ast.UAdd):
            return v
    if isinstance(node, ast.Name) and node.id in env and not callable(env[node.id]):
        return env[node.id]
    if (
        isinstance(node, ast.Call)
        and isinstance(node.func, ast.Name)
        and callable(env.get(node.func.id))
        and not node.keywords
    ):
        return env[node.func.id](*[ev(a, env) for a in node.args])
    raise ValueError("Invalid expression")


def calculate(expr: str, deg: bool, ans: float):
    s = (
        expr.replace("×", "*").replace("÷", "/").replace("−", "-")
        .replace("π", "pi").replace("√", "sqrt").replace("^", "**")
        .replace("%", "/100")
    )
    s = re.sub(r"(\d+(?:\.\d+)?)!", r"factorial(\1)", s)
    s = re.sub(r"(?<=[\d\)])\s*(?=\(|pi|Ans|[a-z]+\()", "*", s)  # 2π, 3(4+1), 2sin(30)
    return ev(ast.parse(s, mode="eval"), make_env(deg, ans))


def fmt(x) -> str:
    if isinstance(x, float) and x.is_integer() and abs(x) < 1e15:
        return str(int(x))
    return f"{x:.12g}" if isinstance(x, float) else str(x)


# ----------------------------------------------------------- SESSION STATE ---
st.session_state.setdefault("expr", "")
st.session_state.setdefault("last", "")
st.session_state.setdefault("ans", 0.0)
st.session_state.setdefault("history", [])
st.session_state.setdefault("msg", "")

INSERT = {
    "x²": "^2", "xʸ": "^", "n!": "!", "1/x": "1/(", "±": "-(", "EXP": "×10^(",
    "sin": "sin(", "cos": "cos(", "tan": "tan(", "asin": "asin(", "acos": "acos(",
    "atan": "atan(", "log": "log(", "ln": "ln(", "√": "√(", "Ans": "Ans",
}


def press(label: str):
    st.session_state.msg = ""
    if label == "C":
        st.session_state.expr = ""
        st.session_state.last = ""
    elif label == "⌫":
        st.session_state.expr = st.session_state.expr[:-1]
    elif label == "=":
        expr = st.session_state.expr
        if not expr.strip():
            return
        try:
            val = calculate(expr, st.session_state.deg, st.session_state.ans)
            if isinstance(val, complex):
                raise ValueError
            st.session_state.history.insert(0, f"{expr} = {fmt(val)}")
            st.session_state.last = expr + " ="
            st.session_state.ans = val
            st.session_state.expr = fmt(val)
        except ZeroDivisionError:
            st.session_state.msg = "Cannot divide by zero"
        except Exception:
            st.session_state.msg = "Invalid expression"
    else:
        st.session_state.expr += INSERT.get(label, label)


# --------------------------------------------------------------- CONVERTER ---
UNITS = {
    "Length": {"Meter": 1, "Kilometer": 1000, "Centimeter": 0.01, "Millimeter": 0.001,
                  "Mile": 1609.344, "Yard": 0.9144, "Foot": 0.3048, "Inch": 0.0254},
    "Weight": {"Kilogram": 1, "Gram": 0.001, "Milligram": 1e-6, "Tola": 0.01166,
                  "Seer": 0.9331, "Maund": 37.3242, "Pound": 0.45359237, "Ounce": 0.0283495},
    "Area": {"Sq Meter": 1, "Sq Km": 1e6, "Sq Foot": 0.092903, "Sq Yard": 0.836127,
                "Marla": 25.2929, "Kanal": 505.857, "Acre": 4046.856, "Hectare": 10000},
    "Volume": {"Liter": 1, "Milliliter": 0.001, "Cubic Meter": 1000,
                  "Gallon (US)": 3.78541, "Cup": 0.236588, "Fluid Ounce": 0.0295735},
    "Speed": {"m/s": 1, "km/h": 0.277778, "mph": 0.44704, "Knot": 0.514444},
    "Time": {"Second": 1, "Minute": 60, "Hour": 3600, "Day": 86400, "Week": 604800,
                "Year": 31557600},
    "Data": {"Byte": 1, "KB": 1024, "MB": 1024**2, "GB": 1024**3, "TB": 1024**4},
}
TEMPS = ["Celsius", "Fahrenheit", "Kelvin"]


def convert_temp(v, a, b):
    c = v if a == "Celsius" else (v - 32) * 5 / 9 if a == "Fahrenheit" else v - 273.15
    return c if b == "Celsius" else c * 9 / 5 + 32 if b == "Fahrenheit" else c + 273.15


FALLBACK_RATES = {
    "USD": 1.0, "PKR": 280.0, "EUR": 0.92, "GBP": 0.79, "AED": 3.6725, "SAR": 3.75,
    "INR": 83.0, "CNY": 7.2, "JPY": 150.0, "CAD": 1.36, "AUD": 1.52, "TRY": 32.0,
    "QAR": 3.64, "KWD": 0.307, "BDT": 110.0, "MYR": 4.7,
}
POPULAR = ["USD", "PKR", "EUR", "GBP", "AED", "SAR", "INR", "CNY", "JPY", "CAD", "AUD"]


@st.cache_data(ttl=3600, show_spinner=False)
def get_rates():
    try:
        with urlopen("https://open.er-api.com/v6/latest/USD", timeout=6) as r:
            data = json.loads(r.read().decode())
        if data.get("result") == "success":
            return data["rates"], "Live rates", data.get("time_last_update_utc", "")
    except Exception:
        pass
    return FALLBACK_RATES, "Offline - approximate rates (check your internet connection)", ""


# ---------------------------------------------------------------------- UI ---
st.title("Soft Calc")
st.caption("Scientific calculator • Unit converter • Currency converter")

tab_calc, tab_unit, tab_cur = st.tabs(["Calculator", "Units", "Currency"])

# ---- Calculator tab
with tab_calc:
    st.toggle("Degrees (turn off for Radians)", value=True, key="deg")
    st.markdown(
        f"<div class='display'><div class='sub'>{st.session_state.last or '&nbsp;'}</div></div>",
        unsafe_allow_html=True,
    )
    st.text_input("Expression", key="expr", placeholder="Type here or use the buttons",
                  label_visibility="collapsed")
    if st.session_state.msg:
        st.warning(st.session_state.msg)

    rows = [
        ["sin", "cos", "tan", "log", "ln", "√"],
        ["asin", "acos", "atan", "x²", "xʸ", "n!"],
        ["(", ")", "π", "e", "%", "÷"],
        ["7", "8", "9", "×", "C", "⌫"],
        ["4", "5", "6", "−", "Ans", "1/x"],
        ["1", "2", "3", "+", "±", "EXP"],
        ["0", ".", "00", "=", ],
    ]
    with st.container(key="keypad"):
        for r_i, row in enumerate(rows):
            cols = st.columns(6)
            for c_i, label in enumerate(row):
                with cols[c_i]:
                    st.button(label, key=f"k_{r_i}_{c_i}", on_click=press, args=(label,))

    if st.session_state.history:
        with st.expander("History"):
            for h in st.session_state.history[:15]:
                st.write(h)
            if st.button("Clear history"):
                st.session_state.history = []
                st.rerun()

# ---- Units tab
with tab_unit:
    cat = st.selectbox("Category", list(UNITS.keys()) + ["Temperature"])
    c1, c2, c3 = st.columns([2, 2, 2])
    if cat.startswith("Temperature"):
        names = TEMPS
    else:
        names = list(UNITS[cat].keys())
    with c1:
        val = st.number_input("Value", value=1.0, format="%.6f", key="uval")
    with c2:
        u_from = st.selectbox("From", names, key="ufrom")
    with c3:
        u_to = st.selectbox("To", names, index=1 if len(names) > 1 else 0, key="uto")

    if cat.startswith("Temperature"):
        out = convert_temp(val, u_from, u_to)
    else:
        out = val * UNITS[cat][u_from] / UNITS[cat][u_to]
    st.markdown(
        f"<div class='card'><div class='small'>{val:g} {u_from} =</div>"
        f"<div class='big'>{out:,.6g} {u_to}</div></div>",
        unsafe_allow_html=True,
    )

# ---- Currency tab
with tab_cur:
    rates, status, updated = get_rates()
    codes = [c for c in POPULAR if c in rates] + sorted(c for c in rates if c not in POPULAR)
    c1, c2, c3 = st.columns([2, 2, 2])
    with c1:
        amt = st.number_input("Amount", value=1.0, min_value=0.0, format="%.2f", key="camt")
    with c2:
        cur_from = st.selectbox("From", codes, index=codes.index("USD"), key="cfrom")
    with c3:
        cur_to = st.selectbox("To", codes, index=codes.index("PKR") if "PKR" in codes else 1, key="cto")

    result = amt / rates[cur_from] * rates[cur_to]
    one = 1 / rates[cur_from] * rates[cur_to]
    st.markdown(
        f"<div class='card'><div class='small'>{amt:,.2f} {cur_from} =</div>"
        f"<div class='big'>{result:,.2f} {cur_to}</div>"
        f"<div class='small'>1 {cur_from} = {one:,.4f} {cur_to}</div></div>",
        unsafe_allow_html=True,
    )
    st.caption(f"{status} {('• ' + updated) if updated else ''}")

    with st.expander("Quick view: 1 unit of selected currency"):
        for c in [x for x in POPULAR if x in rates and x != cur_from]:
            st.write(f"1 {cur_from} → **{1 / rates[cur_from] * rates[c]:,.4f} {c}**")
