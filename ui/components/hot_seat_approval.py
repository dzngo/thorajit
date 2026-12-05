"""Show a short, per-browser approval stamp without rerunning the app."""

import streamlit as st

_component = st.components.v2.component(
    "hot_seat_approval",
    html="<span></span>",
    js=r"""
export default function({data, parentElement}) {
  const duration = 2000;
  const key = `thorajit.hot-seat.approval.${data.room}.${data.vote}.${data.player}`;
  let expires;
  try {
    expires = Number(sessionStorage.getItem(key));
    if (!expires) {
      expires = Date.now() + duration;
      sessionStorage.setItem(key, String(expires));
    }
  } catch (_) {
    expires = Date.now() + duration;
  }
  const selector = '.st-key-hot_approved_question';
  const apply = () => {
    const card = document.querySelector(selector);
    if (!card) return;
    let stamp = card.querySelector('.hot-approved-stamp');
    if (Date.now() >= expires) {
      if (stamp) stamp.remove();
      return;
    }
    if (!stamp) {
      stamp = document.createElement('span');
      stamp.className = 'hot-approved-stamp';
      stamp.setAttribute('role', 'status');
      stamp.textContent = 'Question approved';
      const remaining = Math.max(0, expires - Date.now());
      stamp.style.opacity = String(Math.min(1, remaining / duration));
      stamp.style.transition = `opacity ${remaining}ms linear`;
      card.appendChild(stamp);
      requestAnimationFrame(() => requestAnimationFrame(() => {
        if (stamp.isConnected) stamp.style.opacity = '0';
      }));
    }
  };
  const observer = new MutationObserver(apply);
  observer.observe(document.body, {childList: true, subtree: true});
  apply();
  const timer = setTimeout(() => { observer.disconnect(); apply(); }, Math.max(0, expires - Date.now()));
  return () => {
    observer.disconnect();
    clearTimeout(timer);
    document.querySelector(selector)?.querySelector('.hot-approved-stamp')?.remove();
  };
}
""",
)


def show_approval(room_code: str, vote_id: str, player_id: str) -> None:
    _component(key="hot_seat_approval", data={"room": room_code, "vote": vote_id, "player": player_id})
