"""Shared visual styling for the Thorajit Streamlit interface."""

import base64
import html
from pathlib import Path
from functools import lru_cache

import streamlit as st

ASSETS = Path(__file__).resolve().parent.parent / "design" / "thorajit" / "assets"
BACKGROUND = ASSETS / "background.webp"
LOGO = ASSETS / "logo-transparent.webp"


@lru_cache(maxsize=None)
def _asset_base64(path: Path) -> str:
    return base64.b64encode(path.read_bytes()).decode("ascii")


def apply_style() -> None:
    background = _asset_base64(BACKGROUND)
    vietnamese = _asset_base64(ASSETS / "nunito-vietnamese-wght-normal.woff2")
    latin_ext = _asset_base64(ASSETS / "nunito-latin-ext-wght-normal.woff2")
    latin = _asset_base64(ASSETS / "nunito-latin-wght-normal.woff2")
    st.html(f"""
    <style>
    @font-face {{ font-family: 'Nunito'; font-style: normal; font-weight: 200 1000; font-display: swap;
      src: url('data:font/woff2;base64,{vietnamese}') format('woff2');
      unicode-range: U+0102-0103,U+0110-0111,U+0128-0129,U+0168-0169,U+01A0-01A1,U+01AF-01B0,U+0300-0301,U+0303-0304,U+0308-0309,U+0323,U+0329,U+1EA0-1EF9,U+20AB; }}
    @font-face {{ font-family: 'Nunito'; font-style: normal; font-weight: 200 1000; font-display: swap;
      src: url('data:font/woff2;base64,{latin_ext}') format('woff2');
      unicode-range: U+0100-02BA,U+02BD-02C5,U+02C7-02CC,U+02CE-02D7,U+02DD-02FF,U+0304,U+0308,U+0329,U+1D00-1DBF,U+1E00-1E9F,U+1EF2-1EFF,U+2020,U+20A0-20AB,U+20AD-20C0,U+2113,U+2C60-2C7F,U+A720-A7FF; }}
    @font-face {{ font-family: 'Nunito'; font-style: normal; font-weight: 200 1000; font-display: swap;
      src: url('data:font/woff2;base64,{latin}') format('woff2');
      unicode-range: U+0000-00FF,U+0131,U+0152-0153,U+02BB-02BC,U+02C6,U+02DA,U+02DC,U+0304,U+0308,U+0329,U+2000-206F,U+20AC,U+2122,U+2191,U+2193,U+2212,U+2215,U+FEFF,U+FFFD; }}
    .stApp {{ background: #dfebce url('data:image/webp;base64,{background}') center top / cover fixed no-repeat; color: #603112; }}
    [data-testid="stHeader"] {{ background: transparent; }}
    [data-testid="stAppViewContainer"] > .main {{ background: transparent; }}
    [data-testid="stMainBlockContainer"] {{ max-width: 520px; padding: 1rem 1.2rem 4rem; }}
    .stApp, .stApp p, .stApp label, .stApp button, .stApp input, .stApp textarea {{ font-family: 'Nunito', sans-serif; color: #603112; }}
    .stApp h1, .stApp h2, .stApp h3 {{ font-family: 'Nunito', sans-serif; color: #603112; font-weight: 900; }}
    .stApp h2 {{ background: #ffedcf; border-radius: 3rem; text-align: center; padding: .65rem 1rem;
      margin-bottom: .65rem; font-size: 2rem; line-height: 1.15; }}
    .stApp h3 {{ font-size: 1.35rem; }}
    .participation-progress {{ padding: .25rem 0; }}
    .participation-progress-head {{ display: flex; align-items: center; justify-content: space-between; gap: .75rem; margin-bottom: .75rem; }}
    .participation-progress-label {{ font-weight: 800; color: #603112; }}
    .participation-progress-count {{ background: #f3e2c4; border-radius: 999px; padding: .2rem .65rem;
      white-space: nowrap; font-weight: 800; color: #603112; }}
    .participation-progress-track {{ height: .75rem; overflow: hidden; border-radius: 999px; background: #e7d6b7; }}
    .participation-progress-fill {{ height: 100%; background: #63750c; border-radius: inherit; }}
    [data-testid="stImage"] {{ margin: auto; }}
    [data-testid="stCaptionContainer"] p {{ color: #6b492d; }}
    [data-testid="stVerticalBlock"][class*="st-key-card_"] {{ background: #fff0d4; border: 2px solid #9b5c24; border-radius: 24px; padding: 1rem; box-shadow: 0 5px 0 #957a4b33; }}
    div.stButton button {{ min-height: 3.5rem; border-radius: 999px; font-weight: 900; font-size: 1.12rem; border: 2px solid #9d591e; background: #fff0d4; color: #603112; box-shadow: 0 4px 0 #84512c;
      transition: transform .1s ease, box-shadow .1s ease; }}
    div.stButton > button[kind="primary"] {{ background: #a45617; border-color: #8e4817; color: #fff1d8; box-shadow: 0 5px 0 #69350f; }}
    .st-key-hot_seat_take div.stButton > button[kind="primary"] {{ background: #63750c; border-color: #4e5f08; color: #fff0d4; box-shadow: 0 4px 0 #4d5c09; }}
    .st-key-hot_seat_take div.stButton > button[kind="primary"]:hover {{ background: #53640a; color: #fff8ed; }}
    div.stButton button p {{ color: inherit; font-size: 1.15rem; font-weight: 900; }}
    div.stButton button:hover {{ border-color: #6e7b17; color: #603112; background: #f7dfad; }}
    div.stButton > button[kind="primary"]:hover {{ background: #8d4815; color: #fff8ed; }}
    .stApp div.stButton > button:active:not(:disabled) {{ transform: translateY(3px); box-shadow: 0 1px 0 #4c3218; }}
    .stApp div.stButton > button.thorajit-processing {{ pointer-events: none; opacity: .75; }}
    .stApp div.stButton > button.thorajit-processing::before {{ content: ""; display: inline-block;
      flex: 0 0 1.8rem; width: 1.8rem; height: 1rem; margin-right: .45rem;
      background-image: radial-gradient(circle, #f3d28a 0 3px, transparent 3.5px),
        radial-gradient(circle, #e9ad45 0 3px, transparent 3.5px),
        radial-gradient(circle, #c67817 0 3px, transparent 3.5px);
      background-size: .6rem 1rem; background-repeat: no-repeat; background-position: 0 0, .6rem 0, 1.2rem 0;
      animation: action-loading-dots 1.2s ease-in-out infinite; }}
    @media (prefers-reduced-motion: reduce) {{ div.stButton > button {{ transition: none; }} }}
    @media (prefers-reduced-motion: reduce) {{ .stApp div.stButton > button.thorajit-processing::before {{ animation: none; }} }}
    div.stButton button:focus-visible, .stApp input:focus-visible, .stApp textarea:focus-visible {{ outline: 3px solid #4a6414; outline-offset: 3px; }}
    [data-testid="stPopoverButton"] {{ min-height: 3.5rem; border-radius: 999px; font-weight: 900;
      font-size: 1.12rem; border: 2px solid #9d591e; background: #fff0d4; color: #603112;
      box-shadow: 0 4px 0 #84512c; }}
    [data-testid="stPopoverButton"] p {{ color: inherit; font-size: 1.15rem; font-weight: 900; }}
    [data-testid="stPopoverButton"]:hover {{ border-color: #6e7b17; color: #603112; background: #f7dfad; }}
    [data-testid="stPopoverButton"]:focus-visible {{ outline: 3px solid #4a6414; outline-offset: 3px; }}
    [data-testid="stPopoverButton"] > div > [aria-hidden="true"] {{ display: none; }}
    .st-key-answer_host_controls [data-testid="stPopoverButton"],
    .st-key-guess_host_controls [data-testid="stPopoverButton"] {{ background: #45372f; border-color: #30251f;
      color: #fff0d4; box-shadow: 0 4px 0 #30251f; }}
    .st-key-answer_host_controls [data-testid="stPopoverButton"]:hover,
    .st-key-guess_host_controls [data-testid="stPopoverButton"]:hover {{ background: #30251f;
      border-color: #211914; color: #fff0d4; }}
    [class*="_question_loading"] [data-testid="stIconMaterial"],
    [class*="_confirm_loading"] [data-testid="stIconMaterial"],
    [class*="_suggest_loading_"] [data-testid="stIconMaterial"] {{ display: none; }}
    [class*="_question_loading"] button::before,
    [class*="_confirm_loading"] button::before,
    [class*="_suggest_loading_"] button::before {{ content: ""; display: inline-block; flex: 0 0 1.8rem;
      width: 1.8rem; height: 1rem; margin-right: .45rem;
      background-image: radial-gradient(circle, #f3d28a 0 3px, transparent 3.5px),
        radial-gradient(circle, #e9ad45 0 3px, transparent 3.5px),
        radial-gradient(circle, #c67817 0 3px, transparent 3.5px);
      background-size: .6rem 1rem; background-repeat: no-repeat; background-position: 0 0, .6rem 0, 1.2rem 0;
      animation: action-loading-dots 1.2s ease-in-out infinite; }}
    @keyframes action-loading-dots {{
      0%, 100% {{ background-position: 0 0, .6rem 0, 1.2rem 0; }}
      25% {{ background-position: 0 -.25rem, .6rem 0, 1.2rem 0; }}
      40% {{ background-position: 0 0, .6rem -.25rem, 1.2rem 0; }}
      55% {{ background-position: 0 0, .6rem 0, 1.2rem -.25rem; }}
      70% {{ background-position: 0 0, .6rem 0, 1.2rem 0; }} }}
    @media (prefers-reduced-motion: reduce) {{ [class*="_question_loading"] button::before,
      [class*="_confirm_loading"] button::before, [class*="_suggest_loading_"] button::before {{ animation: none; }} }}
    [class*="_busy"] div.stButton > button:disabled,
    [class*="_question_loading"] div.stButton > button:disabled,
    [class*="_suggest_loading_"] div.stButton > button:disabled {{ opacity: .72; background: #fff0d4 !important;
      border-color: #9d591e !important; color: #603112 !important; box-shadow: 0 4px 0 #84512c !important; }}
    [class*="_confirm_busy"] div.stButton > button:disabled,
    [class*="_confirm_loading"] div.stButton > button:disabled,
    [class*="_submit_suggest_busy_"] div.stButton > button:disabled {{ opacity: .72; background: #63750c !important;
      border-color: #4e5f08 !important; color: #fff0d4 !important; box-shadow: 0 4px 0 #4d5c09 !important; }}
    .st-key-question_setup [class*="_theme_busy"] div.stButton > button:disabled,
    .st-key-question_setup [class*="_theme_during_confirmation_busy"] div.stButton > button:disabled,
    .st-key-question_setup [class*="_theme_loading"] div.stButton > button:disabled {{
      opacity: .72; background: #dce5a6 !important; border: 0 !important; color: #354300 !important; box-shadow: none !important; }}
    .st-key-question_setup [class*="_theme_loading"] button::before {{ content: ""; display: inline-block;
      flex: 0 0 1.8rem; width: 1.8rem; height: 1rem; margin-right: .3rem;
      background-image: radial-gradient(circle, #f3d28a 0 3px, transparent 3.5px),
        radial-gradient(circle, #e9ad45 0 3px, transparent 3.5px), radial-gradient(circle, #c67817 0 3px, transparent 3.5px);
      background-size: .6rem 1rem; background-repeat: no-repeat; background-position: 0 0, .6rem 0, 1.2rem 0;
      animation: action-loading-dots 1.2s ease-in-out infinite; }}
    @media (prefers-reduced-motion: reduce) {{ .st-key-question_setup [class*="_theme_loading"] button::before {{ animation: none; }} }}
    .st-key-end_game_popover [data-testid="stPopoverButton"],
    .st-key-leave_game_popover [data-testid="stPopoverButton"] {{ min-height: 3.5rem; border-radius: 999px;
      font-weight: 900; font-size: 1.12rem; border: 2px solid; color: #fff0d4; }}
    .st-key-end_game_popover [data-testid="stPopoverButton"] {{ background: #45372f; border-color: #30251f;
      box-shadow: 0 4px 0 #30251f; }}
    .st-key-leave_game_popover [data-testid="stPopoverButton"] {{ background: #ad4438; border-color: #7e2d26;
      box-shadow: 0 4px 0 #7e2d26; }}
    .st-key-hot_skip_popover [data-testid="stPopoverButton"] {{ background: #ad4438; border-color: #7e2d26;
      color: #fff0d4; box-shadow: 0 4px 0 #7e2d26; }}
    .st-key-hot_skip_popover [data-testid="stPopoverButton"] p {{ color: inherit; }}
    .st-key-hot_skip_popover [data-testid="stPopoverButton"]:hover {{ background: #92352d; border-color: #6f251f; color: #fff0d4; }}
    [class*="_hot_skip_confirm"] div.stButton > button {{ background: #ad4438; border-color: #7e2d26;
      color: #fff0d4; box-shadow: 0 4px 0 #7e2d26; }}
    [class*="_hot_skip_confirm"] div.stButton > button:hover {{ background: #92352d; border-color: #6f251f; color: #fff0d4; }}
    .st-key-confirm_leave_game div.stButton > button {{ background: #ad4438; border-color: #7e2d26;
      color: #fff0d4; box-shadow: 0 4px 0 #7e2d26; }}
    .st-key-confirm_leave_game div.stButton > button:hover {{ background: #92352d;
      border-color: #6f251f; color: #fff0d4; }}
    .st-key-end_game_popover [data-testid="stPopoverButton"] p,
    .st-key-leave_game_popover [data-testid="stPopoverButton"] p {{ color: inherit; font-size: 1.15rem; font-weight: 900; }}
    .st-key-end_game_popover [data-testid="stPopoverButton"]:hover {{ background: #30251f; border-color: #211914; color: #fff0d4; }}
    .st-key-leave_game_popover [data-testid="stPopoverButton"]:hover {{ background: #92352d; border-color: #6f251f; color: #fff0d4; }}
    .st-key-end_game_popover [data-testid="stPopoverButton"] [aria-hidden="true"],
    .st-key-leave_game_popover [data-testid="stPopoverButton"] [aria-hidden="true"] {{ display: none; }}
    [data-baseweb="input"], [data-baseweb="textarea"], [data-baseweb="select"] > div {{ background: #fff0d9 !important; border: 2px solid #a05f26 !important; border-radius: 24px !important; }}
    [data-baseweb="input"] input, [data-baseweb="textarea"] textarea {{ color: #603112 !important; }}
    [data-testid="stTextInput"] input, [data-testid="stTextArea"] textarea {{ background: #fff0d9 !important; border: 0 !important; border-radius: 22px !important; min-height: 3rem; padding: .7rem 1rem; }}
    [class*="st-key-card_answer_"] textarea:focus-visible {{ outline: none; }}
    [class*="st-key-card_answer_"] [data-testid="stTextAreaRootElement"] {{
      border: 2px solid #a05f26 !important; border-radius: 24px; }}
    [class*="st-key-card_answer_"] [data-testid="stTextAreaRootElement"]:focus-within {{
      border-color: #78451f !important; box-shadow: none; }}
    [class*="st-key-card_answer_"] [data-testid="InputInstructions"] {{ display: none; }}
    [data-testid="stAlert"] {{ border-radius: 22px; background: #fff0d4; color: #603112; }}
    [data-testid="stExpander"] {{ background: #fff0d4aa; border: 1px solid #a36b32; border-radius: 20px; }}
    /* The welcome screen is a game cover: larger actions and a softer title panel. */
    .st-key-welcome {{ gap: 1.4rem !important; }}
    .st-key-welcome h2 {{ padding: 1.45rem 1.25rem; border-radius: 42% 46% 40% 44% / 48% 44% 52% 46%;
      background: #ffedcf; font-size: clamp(1.65rem, 7vw, 2.1rem); }}
    .st-key-welcome .stButton > button {{ min-height: 5rem; border-width: 3px; }}
    .st-key-game_panel_buttons [data-testid="stHorizontalBlock"] {{ flex-wrap: nowrap !important; }}
    .st-key-game_panel_buttons [data-testid="stColumn"] {{ min-width: 0 !important; }}
    .st-key-welcome .stButton > button p {{ font-size: 1.6rem; }}
    .st-key-welcome .st-key-entry_join button {{ border-color: #83951b; box-shadow: 0 5px 0 #586711;
      background: linear-gradient(165deg, #fff1d8 75%, #dae5a0 75%); }}
    .st-key-welcome [data-testid="stExpander"] {{ margin: .5rem auto 0; width: min(100%, 24rem); }}
    [data-testid="stPills"] button, [data-testid="stSegmentedControl"] button {{ background: #fff0d4; color: #603112; border: 1px solid #aa773d; border-radius: 20px; font-weight: 800; }}
    [data-testid="stPills"] button[aria-pressed="true"], [data-testid="stSegmentedControl"] button[aria-pressed="true"] {{ background: #e0e8a3; border: 2px solid #718615; color: #354300; }}
    [class*="_theme_select"] [role="radiogroup"] {{ display: grid; grid-auto-flow: row !important;
      grid-template-columns: repeat(2, minmax(0, 1fr)); gap: .5rem; }}
    [class*="_level_select"] [role="radiogroup"] {{ display: grid; grid-auto-flow: row !important;
      grid-template-columns: repeat(2, minmax(0, 1fr)); gap: .5rem; }}
    [class*="_theme_select"] [role="radio"], [class*="_level_select"] [role="radio"] {{
      min-height: 3rem; background: #fff0d4; color: #603112; border: 2px solid #a56b32;
      border-radius: 18px; font-weight: 800; }}
    [class*="_theme_select"] [role="radio"][aria-checked="true"],
    [class*="_level_select"] [role="radio"][aria-checked="true"] {{ background: #dce8a5; border-color: #718615; }}
    [class*="_theme_select"] [role="radio"][aria-checked="true"]::after,
    [class*="_level_select"] [role="radio"][aria-checked="true"]::after {{ content: "✓"; color: #4a6414;
      font-size: 1.1rem; font-weight: 900; margin-left: .35rem; }}
    .st-key-card_theme_selection {{ border: 0 !important; border-radius: 2rem !important;
      background: #fff0d9 !important; padding: 1.5rem !important; }}
    .st-key-card_theme_selection h2 {{ background: none !important; padding: 0 !important;
      font-size: clamp(2rem, 6vw, 2.8rem) !important; }}
    .st-key-card_theme_selection [data-testid="stWidgetLabel"] p {{ font-size: 1.1rem; font-weight: 900; }}
    .st-key-card_theme_selection [role="radio"] {{ background: #f3e2c4; border: 2px solid transparent;
      border-radius: 999px; font-size: 1rem; }}
    .st-key-card_theme_selection [role="radio"][aria-checked="true"] {{ background: #819439;
      border-color: #819439; color: #fff7e6; }}
    .st-key-card_theme_selection [role="radio"][aria-checked="true"] p {{ color: #fff7e6 !important; }}
    .st-key-card_theme_selection [role="radio"][aria-checked="true"]::after {{ color: #fff7e6; }}
    .st-key-card_theme_selection [role="radio"]:hover {{ background: #c6d88c; border-color: #819439; }}
    .st-key-card_theme_selection [role="radio"][aria-checked="true"]:hover {{ background: #97a94b;
      border-color: #71852e; }}
    .st-key-card_theme_selection [role="radio"][aria-checked="true"]:hover p {{ color: #263300 !important; }}
    .st-key-card_theme_selection [role="radio"][aria-checked="true"]:hover::after {{ color: #263300; }}
    [class*="_vibe_confirm"] div.stButton > button[kind="primary"] {{ background: #63750c; border-color: #4e5f08; box-shadow: 0 5px 0 #4d5c09; }}
    [class*="_vibe_confirm"] div.stButton > button[kind="primary"]:hover {{ background: #53640a; }}
    .st-key-hot_vibe_popover [data-testid="stPopoverButton"] {{ background: #63750c; border-color: #4e5f08;
      color: #fff0d4; box-shadow: 0 5px 0 #4d5c09; }}
    .st-key-hot_vibe_popover [data-testid="stPopoverButton"] p {{ color: inherit; }}
    .st-key-hot_vibe_popover [data-testid="stPopoverButton"]:hover {{ background: #53640a; color: #fff0d4; }}
    .room-card-title {{ margin: 0 0 .5rem; overflow-wrap: anywhere; color: #603112; font-size: 1.45rem; font-weight: 900; }}
    .room-details {{ margin: 0; }}
    .room-detail {{ display: flex; justify-content: space-between; align-items: baseline; gap: 1rem;
      padding: .55rem 0; border-top: 1px solid #d9bd8d; overflow-wrap: anywhere; }}
    .room-detail dt {{ color: #795538; font-weight: 700; }}
    .room-detail dd {{ margin: 0; text-align: right; min-width: 0; font-weight: 800; }}
    .round-context {{ display: flex; flex-direction: column; align-items: center; gap: .45rem; margin: .4rem 0 1rem; }}
    .round-pill, .role-pill {{ padding: .35rem 1rem; border-radius: 999px; font-weight: 900; text-align: center;
      max-width: 100%; overflow-wrap: anywhere; }}
    .round-pill {{ background: #986137; color: #fff0d4; }}
    .role-pill {{ background: #f7dfad; color: #603112; }}
    .waiting-card {{ text-align: center; color: #603112; background: #fff0d4; border-radius: 28px;
      padding: .5rem 1rem; box-shadow: 0 5px 0 #957a4b33; }}
    .rejection-stamp-wrap {{ display: flex; justify-content: center; padding: .8rem 1rem; }}
    .rejection-stamp {{ display: inline-block; max-width: 100%; padding: .45rem 1rem;
      border: 4px solid #d6533d; border-radius: 16px; background: #fff0d4; color: #a93524;
      box-shadow: 0 3px 0 #bd9a7b55; transform: rotate(-3deg); text-align: center;
      font-size: clamp(1.3rem, 5vw, 2rem); line-height: 1.15; font-weight: 900; overflow-wrap: anywhere; }}
    .question-card.rejected-question {{ position: relative; }}
    .rejected-question .rejection-stamp {{ position: absolute; left: 50%; top: 65%;
      width: max-content; max-width: 90%; transform: translate(-50%, -50%) rotate(-3deg);
      background: rgba(255, 240, 212, .88); }}
    .st-key-hot_approved_question {{ position: relative; }}
    .hot-approved-stamp {{ position: absolute; z-index: 3; left: 50%; top: 60%;
      transform: translate(-50%, -50%) rotate(-3deg); width: max-content; max-width: 90%;
      padding: .45rem 1rem; border: 4px solid #63750c; border-radius: 16px;
      background: rgba(255, 240, 212, .94); color: #4e5f08; box-shadow: 0 3px 0 #7d8c4355;
      font-size: clamp(1.3rem, 5vw, 2rem); line-height: 1.15; font-weight: 900;
      text-align: center; overflow-wrap: anywhere; pointer-events: none; }}
    .waiting-title {{ padding: 1rem .3rem .4rem; font-size: clamp(1.45rem, 5vw, 2rem);
      line-height: 1.2; font-weight: 900; overflow-wrap: anywhere; }}
    .waiting-card.small-title .waiting-title {{ font-size: clamp(1.1rem, 3.8vw, 1.5rem); }}
    .waiting-detail {{ padding: .5rem .5rem .4rem; font-size: 1.1rem; }}
    .waiting-dots {{ display: flex; justify-content: center; gap: .8rem; padding: .5rem; }}
    .waiting-dots span {{ width: .8rem; height: .8rem; border-radius: 50%; background: #e9ad45;
      animation: waiting-bounce 1.2s ease-in-out infinite; }}
    .waiting-dots span:first-child {{ background: #f3d28a; }}
    .waiting-dots span:nth-child(2) {{ animation-delay: .15s; }}
    .waiting-dots span:last-child {{ background: #c67817; animation-delay: .3s; }}
    @keyframes waiting-bounce {{ 0%, 60%, 100% {{ transform: translateY(0); }} 30% {{ transform: translateY(-.3rem); }} }}
    @media (prefers-reduced-motion: reduce) {{ .waiting-dots span {{ animation: none; }} }}
    .answer-summary {{ background: #fff0d4; border: 2px solid #e3c99c; border-radius: 24px;
      padding: 1rem 1.2rem; margin: .5rem 0 1rem; overflow-wrap: anywhere; }}
    .answer-summary-label {{ font-weight: 900; margin-bottom: .35rem; }}
    .answer-summary-value {{ font-size: 1.2rem; font-weight: 800; }}
    .question-card {{ background: #fff0d4; border: 2px solid #f6e2bd; border-radius: 28px;
      padding: 2rem 1.4rem; margin: .5rem 0 1rem; text-align: center; overflow-wrap: anywhere;
      color: #603112; font-size: clamp(1.45rem, 5vw, 2rem); line-height: 1.2; font-weight: 900;
      box-shadow: 0 5px 0 #957a4b33; }}
    [class*="st-key-question_card_menu_"] [data-testid="stPopoverButton"] {{ background: #fff0d4 !important;
      border: 2px solid #f6e2bd !important; border-radius: 28px !important;
      padding: 2rem 1.4rem !important; margin: .5rem 0 1rem; min-height: 0;
      box-shadow: 0 5px 0 #957a4b33 !important; color: #603112 !important; }}
    [class*="st-key-question_card_menu_"] [data-testid="stPopoverButton"] p {{ color: #603112 !important;
      font-size: clamp(1.45rem, 5vw, 2rem) !important; line-height: 1.2; font-weight: 900 !important;
      text-align: center; overflow-wrap: anywhere; }}
    [class*="st-key-question_card_menu_"] [data-testid="stPopoverButton"] [aria-hidden="true"] {{ display: none; }}
    .st-key-question_setup {{ background: #fff0d4; border: 2px solid #f6e2bd; border-radius: 999px;
      padding: .45rem .55rem .45rem 1rem; box-shadow: 0 5px 0 #957a4b33; }}
    .st-key-question_setup [data-testid="stHorizontalBlock"] {{ flex-wrap: nowrap !important; }}
    .st-key-question_setup [data-testid="stColumn"] {{ min-width: 0 !important; }}
    .st-key-question_setup [data-testid="stColumn"]:last-child {{ min-width: 5.5rem !important; }}
    .question-setup-text {{ display: flex; align-items: center; gap: .65rem; min-width: 0;
      color: #603112; font-size: clamp(1rem, 3.6vw, 1.2rem); font-weight: 900; line-height: 1.2;
      overflow-wrap: anywhere; }}
    .question-context {{ background: #fff0d4; border: 2px solid #f6e2bd; border-radius: 999px;
      padding: .75rem 1rem; margin: .4rem 0 .6rem; box-shadow: 0 5px 0 #957a4b33; }}
    .st-key-question_setup div.stButton button {{ min-height: 2.6rem; padding: .4rem .65rem;
      background: #dce5a6; border: 0; color: #354300; box-shadow: none; }}
    .st-key-question_setup div.stButton button p {{ font-size: 1rem; }}
    .st-key-question_setup div.stButton button:hover {{ background: #cbd889; color: #354300; }}
    .st-key-saved_question_grid [data-testid="stHorizontalBlock"] {{ overflow-x: auto; flex-wrap: nowrap; }}
    .st-key-saved_question_grid [data-testid="stHorizontalBlock"] > [data-testid="stColumn"] {{ min-width: min(17rem, 85vw); }}
    [class*="_saved_use_"] div.stButton > button[kind="primary"] {{ background: #63750c; border-color: #4e5f08; box-shadow: 0 5px 0 #4d5c09; }}
    [class*="_saved_use_"] div.stButton > button[kind="primary"]:hover {{ background: #53640a; }}
    [class*="_question_confirm"] div.stButton > button[kind="primary"] {{ background: #63750c; border-color: #4e5f08; box-shadow: 0 5px 0 #4d5c09; }}
    [class*="_question_confirm"] div.stButton > button[kind="primary"]:hover {{ background: #53640a; }}
    .judgment-card {{ background: #fff0d4; border: 2px solid #9b5c24; border-radius: 22px;
      padding: .8rem 1rem 1rem; margin: .65rem 0; overflow-wrap: anywhere; }}
    .judgment-card.storyteller {{ background: #f1f4cb; border-color: #78891b; }}
    .judgment-author {{ display: inline-block; background: #98501c; color: #fff0d4;
      border-radius: 999px; padding: .2rem .75rem; font-weight: 800; }}
    .judgment-card.storyteller .judgment-author {{ background: #63750c; }}
    .judgment-answer {{ margin-top: .5rem; font-size: 1.2rem; font-weight: 900; }}
    .decision-prompt {{ background: #fff0d4; border-radius: 24px; padding: 1rem; text-align: center;
      color: #603112; font-size: 1.15rem; font-weight: 900; overflow-wrap: anywhere;
      box-shadow: 0 4px 0 #957a4b33; }}
    .decision-status {{ border: 2px solid #98501c; border-radius: 24px; padding: .85rem 1rem;
      background: #f8e2b5; color: #603112; font-size: 1.3rem; font-weight: 900; text-align: center; }}
    .decision-status.correct {{ border-color: #63750c; background: #e0e9b0; color: #354300; }}
    .decision-status.even_better {{ background: #4f650f; border-color: #394b09; color: #fff8e9; }}
    .decision-status.exactly {{ background: #758b36; border-color: #566a26; color: #fff8e9; }}
    .decision-status.almost {{ background: #e4bb63; border-color: #a97924; color: #603112; }}
    .decision-status.not_quite {{ background: #d59278; border-color: #a45e4c; color: #4c2418; }}
    [class*="_modify_answer_"] div.stButton > button[kind="primary"] {{ background: #63750c; border-color: #4e5f08; box-shadow: 0 5px 0 #4d5c09; }}
    [class*="_modify_answer_"] div.stButton > button[kind="primary"]:hover {{ background: #53640a; }}
    [class*="_submit_answer_"] div.stButton > button[kind="primary"] {{ background: #63750c; border-color: #4e5f08; box-shadow: 0 5px 0 #4d5c09; }}
    [class*="_submit_answer_"] div.stButton > button[kind="primary"]:hover {{ background: #53640a; }}
    [class*="_judgment_even_better"] div.stButton > button {{ background: #4f650f; border-color: #394b09; color: #fff8e9; box-shadow: 0 4px 0 #394b09; }}
    [class*="_judgment_exactly"] div.stButton > button {{ background: #758b36; border-color: #566a26; color: #fff8e9; box-shadow: 0 4px 0 #566a26; }}
    [class*="_judgment_almost"] div.stButton > button {{ background: #e4bb63; border-color: #a97924; color: #603112; box-shadow: 0 4px 0 #a97924; }}
    [class*="_judgment_not_quite"] div.stButton > button {{ background: #d59278; border-color: #a45e4c; color: #4c2418; box-shadow: 0 4px 0 #a45e4c; }}
    [class*="_judgment_even_better"] div.stButton > button:hover {{ background: #607a19; color: #fff8e9; }}
    [class*="_judgment_exactly"] div.stButton > button:hover {{ background: #637a2a; color: #fff8e9; }}
    [class*="_judgment_almost"] div.stButton > button:hover {{ background: #f0c978; color: #603112; }}
    [class*="_judgment_not_quite"] div.stButton > button:hover {{ background: #e2a38d; color: #4c2418; }}
    [class*="_judgment_"] div.stButton > button p {{ color: inherit; }}
    [class*="_next_turn_action"] div.stButton > button[kind="primary"],
    [class*="_view_results"] div.stButton > button[kind="primary"],
    .st-key-results_return_lobby div.stButton > button[kind="primary"],
    .st-key-results_back_entry div.stButton > button[kind="primary"] {{ background: #63750c; border-color: #4e5f08; box-shadow: 0 5px 0 #4d5c09; }}
    [class*="_next_turn_action"] div.stButton > button[kind="primary"]:hover,
    [class*="_view_results"] div.stButton > button[kind="primary"]:hover,
    .st-key-results_return_lobby div.stButton > button[kind="primary"]:hover,
    .st-key-results_back_entry div.stButton > button[kind="primary"]:hover {{ background: #53640a; }}
    .player-columns {{ display: flex; gap: .75rem; overflow-x: auto; padding: .2rem; }}
    .player-columns:focus-visible {{ outline: 3px solid #4a6414; outline-offset: 3px; }}
    .player-column {{ flex: 1 0 100%; min-width: 0; }}
    .player-columns.multiple .player-column {{ flex-basis: calc(50% - .375rem); min-width: 9rem; }}
    .player-row {{ display: flex; justify-content: space-between; gap: .5rem; padding: .4rem 0;
      border-bottom: 1px solid #dec49a; overflow-wrap: anywhere; }}
    .player-row span {{ min-width: 0; }}
    .player-row strong {{ white-space: nowrap; }}
    .vote-card {{ position: relative; display: flex; flex-direction: column; border: 2px solid #98501c; border-radius: 22px; margin: .8rem 0 1.1rem; background: #fff0d5; min-height: 3.75rem; overflow: visible; }}
    .vote-card.correct {{ border-color: #718615; }}
    .vote-background {{ position: absolute; inset: 0; border-radius: 19px; overflow: hidden; }}
    .vote-fill {{ position: absolute; inset: 0 auto 0 0; width: var(--share); background: #eec88b; opacity: .7; }}
    .vote-card.correct .vote-fill {{ background: #cbdc88; }}
    .vote-content {{ position: relative; flex: 1; padding: .65rem 1rem .8rem; display: flex; justify-content: space-between; align-items: center; gap: .5rem; font-size: 1.1rem; font-weight: 900; }}
    .vote-author, .vote-correct {{ position: absolute; color: white; border: 2px solid #fff0d5; border-radius: 999px; background: #94501d; padding: .1rem .65rem; font-weight: 800; font-size: .8rem; }}
    .vote-author {{ position: relative; align-self: flex-start; max-width: calc(100% - 1.4rem);
      margin: 0 .7rem -.8rem; overflow-wrap: anywhere; }}
    .correct .vote-author, .vote-correct {{ background: #63750c; }}
    .vote-correct {{ right: .5rem; top: -.8rem; }}
    .thor-moment-shape {{ position: absolute; z-index: 1; top: -1.7rem; width: 2.2rem; height: 2.2rem;
      border-radius: 38% 55% 43% 55%; opacity: 0; pointer-events: none; }}
    .thor-moment-shape.green {{ left: calc(50% - 2rem); background: #a0ac59; }}
    .thor-moment-shape.gold {{ left: 50%; background: #e7a444; mix-blend-mode: multiply; }}
    .thor-moment-spark {{ position: absolute; z-index: 1; top: -.7rem; color: #b7883e;
      font-size: .8rem; opacity: 0; pointer-events: none; }}
    .thor-moment-spark.left {{ left: calc(50% - 2.7rem); }}
    .thor-moment-spark.right {{ left: calc(50% + 2.1rem); }}
    .thor-moment .thor-moment-shape {{ animation: thor-shape 1.5s ease-out both; }}
    .thor-moment .thor-moment-spark {{ animation: thor-spark 1.5s ease-out both; }}
    .thor-moment-shape.green {{ --thor-start: -1rem; --thor-end: .35rem; }}
    .thor-moment-shape.gold {{ --thor-start: 1rem; --thor-end: -.35rem; }}
    @keyframes thor-shape {{ 0% {{ opacity: 0; transform: translateX(var(--thor-start)) scale(.7) rotate(-10deg); }}
      35% {{ opacity: .75; }} 65% {{ opacity: .75; transform: translateX(var(--thor-end)) scale(1) rotate(8deg); }}
      100% {{ opacity: 0; transform: translateX(var(--thor-end)) scale(.85) rotate(8deg); }} }}
    @keyframes thor-spark {{ 0%, 25% {{ opacity: 0; transform: scale(.5); }}
      50% {{ opacity: .85; }} 100% {{ opacity: 0; transform: translateY(-.8rem) scale(1.1); }} }}
    @media (prefers-reduced-motion: reduce) {{ .thor-moment .thor-moment-shape,
      .thor-moment .thor-moment-spark {{ animation: none; opacity: 0; }} }}
    .st-key-question_toast_slots,
    [data-testid="stLayoutWrapper"]:has(> .st-key-question_toast_slots) {{ display: none; }}
    .vote-columns {{ display: flex; gap: 1rem; overflow-x: auto; padding: .25rem .1rem .4rem; }}
    .vote-columns:has(.thor-moment) {{ padding-top: .8rem; }}
    .vote-columns:focus-visible, .results-rank-columns:focus-visible {{ outline: 3px solid #4a6414; outline-offset: 3px; }}
    .vote-column {{ flex: 1 0 100%; min-width: 0; }}
    .vote-columns.multiple .vote-column {{ flex-basis: calc(50% - .5rem); min-width: 13rem; }}
    .vote-content {{ overflow-wrap: anywhere; }}
    .vote-voters {{ display: flex; flex-wrap: wrap; justify-content: flex-end; gap: .25rem; }}
    .vote-voter {{ position: relative; font-size: 1.5rem; font-weight: 700; }}
    .vote-voter summary {{ cursor: pointer; list-style: none; border-radius: .4rem; }}
    .vote-voter summary::-webkit-details-marker {{ display: none; }}
    .vote-voter summary:focus-visible {{ outline: 3px solid #4a6414; outline-offset: 2px; }}
    .vote-voter-name {{ position: absolute; right: 0; top: 100%; z-index: 2; width: max-content; max-width: min(12rem, 60vw);
      padding: .3rem .6rem; border-radius: .6rem; background: #603112; color: #fff1d8;
      font-size: .85rem; overflow-wrap: anywhere; box-shadow: 0 2px 5px #60311255; }}
    .guess-instruction {{ text-align: center; overflow-wrap: anywhere; }}
    .story-answer-columns {{ display: flex; gap: .75rem; overflow-x: auto; padding: .2rem; }}
    .story-answer-columns:focus-visible {{ outline: 3px solid #4a6414; outline-offset: 3px; }}
    .story-answer-column {{ flex: 1 0 100%; min-width: 0; }}
    .story-answer-columns.multiple .story-answer-column {{ flex-basis: calc(50% - .375rem); min-width: 13rem; }}
    .story-answer {{ display: flex; flex-direction: column; gap: .3rem;
      margin-bottom: .5rem; padding: .75rem 1rem; border: 2px solid #a56b32; border-radius: 18px;
      background: #fff0d4; color: #603112; font-weight: 800; overflow-wrap: anywhere; }}
    .story-answer.own {{ border-color: #718615; background: #e1e9a9; }}
    .story-answer-label {{ color: #354300; font-size: .85rem; font-weight: 900; }}
    .stRadio [role="radiogroup"] {{ display: grid; grid-auto-flow: column; grid-template-rows: repeat(5, auto); grid-auto-columns: minmax(14rem, 1fr); overflow-x: auto; gap: .5rem; }}
    .stRadio [role="radiogroup"] label {{ background: #fff0d4; border: 2px solid #a56b32; border-radius: 18px; padding: .65rem; min-height: 3.5rem; }}
    .stRadio [role="radiogroup"] label p {{ font-size: 1rem; font-weight: 800; overflow-wrap: anywhere; }}
    [class*="_submit_guess_"] div.stButton > button[kind="primary"] {{ background: #63750c; border-color: #4e5f08; box-shadow: 0 5px 0 #4d5c09; }}
    [class*="_submit_guess_"] div.stButton > button[kind="primary"]:hover {{ background: #53640a; }}
    .stRadio [role="radiogroup"] label:has(input:checked) {{ background: #e1e9a9; border-color: #718615; }}
    .results-panels {{ display: grid; grid-template-columns: minmax(0, 1fr) minmax(0, 1fr); gap: .8rem; align-items: start; }}
    .winner-announcement {{ position: relative; overflow: hidden; isolation: isolate; text-align: center;
      background: #fff0d4; border: 2px solid #d7b86f; border-radius: 28px; padding: 2.2rem 1rem;
      margin: 0 0 1rem; box-shadow: 0 5px 0 #957a4b33; }}
    .winner-heading {{ position: relative; color: #603112; font-weight: 900; font-size: 1.1rem;
      margin-bottom: .65rem; }}
    .winner-list {{ position: relative; display: grid; grid-auto-flow: column; grid-template-rows: repeat(var(--winner-rows), auto);
      grid-auto-columns: minmax(10rem, 1fr); gap: .4rem .75rem; overflow-x: auto; }}
    .winner-list:focus-visible {{ outline: 3px solid #4a6414; outline-offset: 3px; }}
    .winner-player {{ min-width: 0; overflow-wrap: anywhere; color: #603112; font-size: 1.4rem; font-weight: 900; }}
    .winner-score {{ color: #6b492d; font-size: .9rem; font-weight: 800; }}
    .unfold-shape {{ position: absolute; z-index: -1; top: -30%; width: 65%; height: 160%;
      opacity: .48; pointer-events: none; }}
    .unfold-shape.left {{ left: -37%; background: #9cae68; border-radius: 43% 58% 48% 40%;
      transform: rotate(-14deg); }}
    .unfold-shape.right {{ right: -39%; background: #dfad62; border-radius: 56% 42% 44% 54%;
      transform: rotate(17deg); }}
    .unfold-shape::after {{ content: ""; position: absolute; inset: 0; opacity: .22;
      background: linear-gradient(145deg, transparent 40%, #705333 40% 58%, transparent 58%);
      border-radius: inherit; }}
    .winner-announcement .unfold-shape.left {{ animation: unfold-left 2.2s ease-out both; }}
    .winner-announcement .unfold-shape.right {{ animation: unfold-right 2.2s ease-out both; }}
    @keyframes unfold-left {{ from {{ opacity: 0; transform: translateX(-45%) rotate(-28deg) scale(.8); }}
      to {{ opacity: .48; transform: translateX(0) rotate(-14deg) scale(1); }} }}
    @keyframes unfold-right {{ from {{ opacity: 0; transform: translateX(45%) rotate(31deg) scale(.8); }}
      to {{ opacity: .48; transform: translateX(0) rotate(17deg) scale(1); }} }}
    @media (prefers-reduced-motion: reduce) {{ .winner-announcement .unfold-shape {{ animation: none; }} }}
    .results-ranking, .wg-results-panel {{ background: #fff0d4; border: 2px solid #9b5c24; border-radius: 22px; padding: 1rem; margin-bottom: .8rem; overflow-wrap: anywhere; }}
    .results-ranking h3, .wg-results-section-title {{ font-size: 1.15rem; font-weight: 900; margin: 0 0 .7rem; }}
    .results-rank-columns {{ display: flex; overflow-x: auto; gap: .7rem; }}
    .results-rank-column {{ flex: 1 0 100%; min-width: 10rem; }}
    .results-rank-columns.multiple .results-rank-column {{ flex-basis: calc(50% - .35rem); }}
    .results-row {{ display: flex; gap: .4rem; align-items: baseline; padding: .5rem 0; border-bottom: 1px solid #d8bb87; }}
    .results-row span {{ flex: 1; min-width: 0; }}
    .results-row b:last-child {{ white-space: nowrap; }}
    .wg-results-stat-grid {{ display: grid; gap: .55rem; }}
    .wg-results-panel > summary {{ cursor: pointer; }}
    .wg-results-panel > summary:focus-visible, .wg-results-bestie-columns:focus-visible {{ outline: 3px solid #4a6414; outline-offset: 3px; }}
    .wg-results-bestie-columns {{ display: flex; gap: .7rem; overflow-x: auto; padding: .4rem .1rem; }}
    .wg-results-bestie-column {{ display: grid; align-content: start; gap: .55rem; flex: 1 0 100%; min-width: 12rem; }}
    .wg-results-bestie-columns.multiple .wg-results-bestie-column {{ flex-basis: calc(50% - .35rem); }}
    .wg-results-stat-card, .wg-results-bestie-card {{ background: #f8e2b5; border-radius: 14px; padding: .6rem; }}
    .wg-results-stat-title, .wg-results-bestie-owner {{ font-weight: 900; }}
    .wg-results-stat-subtitle {{ color: #795538; font-size: .85rem; }}
    .wg-results-stat-value, .wg-results-bestie-value {{ font-weight: 700; }}
    .stApp div.stButton > button[kind="primary"] {{ background-image: linear-gradient(155deg,
      rgba(55, 35, 12, .08) 0 22%, transparent 22% 78%, rgba(55, 35, 12, .1) 78%); }}
    @media (min-width: 900px) {{
      .stApp:has(.results-panels) [data-testid="stMainBlockContainer"],
      .stApp:has(.vote-columns.multiple) [data-testid="stMainBlockContainer"] {{ max-width: 960px; }}
    }}
    @media (max-width: 600px) {{
      .results-panels {{ grid-template-columns: minmax(0, 1fr); }}
      .results-rank-columns.multiple .results-rank-column,
      .wg-results-bestie-columns.multiple .wg-results-bestie-column {{ flex-basis: 100%; }}
      .stRadio [role="radiogroup"]:has(> div:nth-child(6)) {{ grid-auto-columns: max(14rem, 72vw); }}
    }}
    </style>
    """)


def render_brand() -> None:
    with st.container(horizontal_alignment="center"):
        st.image(str(LOGO), width=260, alt="Thorajit")


def question_card(question: str, *, rejected: bool = False) -> None:
    """Display the current prompt consistently across the round."""
    text = html.escape(str(question))
    stamp = '<div class="rejection-stamp" role="status">Question rejected</div>' if rejected else ''
    class_name = 'question-card rejected-question' if rejected else 'question-card'
    st.html(f'<div class="{class_name}" role="group" aria-label="Question">{text}{stamp}</div>')


def question_context(theme: str, level: str) -> None:
    """Display the confirmed round's theme and level without editing controls."""
    text = f"{theme} · {level.title()}"
    st.html(f'<div class="question-context"><div class="question-setup-text">{html.escape(text)}</div></div>')


def rejection_stamp() -> None:
    """Show a readable verdict in the game's rejection treatment."""
    st.html('<div class="rejection-stamp-wrap"><div class="rejection-stamp" role="status">'
            'Question rejected</div></div>')


def participation_progress(label: str, completed: int, total: int, *, show_count: bool = True) -> None:
    """Display shared participation without exposing individual responses."""
    total = max(0, total)
    completed = max(0, min(completed, total))
    width = 100 * completed / total if total else 0
    count = f'<span class="participation-progress-count">{completed} of {total}</span>' if show_count else ''
    st.html(
        f'<div class="participation-progress"><div class="participation-progress-head">'
        f'<span class="participation-progress-label">{html.escape(label)}</span>{count}</div>'
        f'<div class="participation-progress-track" role="progressbar" aria-label="{html.escape(label, quote=True)}" '
        f'aria-valuemin="0" aria-valuemax="{total}" aria-valuenow="{completed}" '
        f'aria-valuetext="{completed} of {total}">'
        f'<div class="participation-progress-fill" style="width:{width:.2f}%"></div></div></div>'
    )


def waiting_card(title: str, detail: str, *, small_title: bool = False) -> None:
    """Show a non-interactive waiting status with an accessible text equivalent."""
    detail_html = f'<div class="waiting-detail">{html.escape(detail)}</div>' if detail else ""
    card_class = "waiting-card" if detail else "waiting-card compact"
    if small_title:
        card_class += " small-title"
    st.html(f'<div class="{card_class}" role="status"><div class="waiting-title">{html.escape(title)}</div>'
            f'{detail_html}<div class="waiting-dots" aria-hidden="true"><span></span><span></span><span></span></div></div>')


def answer_card(label: str, answer: str) -> None:
    """Display a player's own submitted answer or guess as non-interactive content."""
    st.html(f'<div class="answer-summary"><div class="answer-summary-label">{html.escape(label)}</div>'
            f'<div class="answer-summary-value">{html.escape(str(answer))}</div></div>')


def thorajit_decoration() -> str:
    """Decorative shapes for the special single-correct-guess reveal."""
    return ('<span class="thor-moment-shape green" aria-hidden="true"></span>'
            '<span class="thor-moment-shape gold" aria-hidden="true"></span>'
            '<span class="thor-moment-spark left" aria-hidden="true">✦</span>'
            '<span class="thor-moment-spark right" aria-hidden="true">✦</span>')


def winner_announcement(players: list, scores: dict) -> None:
    """Celebrate all winners, retaining their names and scores as readable text."""
    heading = "It's a tie!" if len(players) > 1 else "We have a winner!"
    rows = ''.join(
        f'<div class="winner-player">{html.escape(getattr(player, "emoji", "") or "")} '
        f'{html.escape(player.name)}<div class="winner-score">{html.escape(str(scores.get(player.player_id, 0)))} pts</div></div>'
        for player in players
    )
    cue = '<div class="winner-score">Scroll sideways to see all winners →</div>' if len(players) > 5 else ''
    st.html(f'''<section class="winner-announcement" role="status">
      <span class="unfold-shape left" aria-hidden="true"></span><span class="unfold-shape right" aria-hidden="true"></span>
      <div class="winner-heading">{heading}</div>{cue}
      <div class="winner-list" style="--winner-rows:{min(len(players), 5)}" role="region" tabindex="0" aria-label="Winners">{rows}</div></section>''')


def decision_status(judgment: str | bool) -> None:
    """Show the Storyteller's decision as a status rather than an action."""
    from services.two_player_game import JUDGMENTS
    label = JUDGMENTS[judgment][0] if isinstance(judgment, str) and judgment in JUDGMENTS else ("✓ Correct!" if judgment is True else "Not quite")
    if isinstance(judgment, str) and judgment in JUDGMENTS:
        style = f"decision-status {judgment}"
    else:
        style = "decision-status correct" if judgment is True else "decision-status"
    st.html(f'<div class="{style}" role="status">{label}</div>')
