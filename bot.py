import os
from dotenv import load_dotenv
from datetime import date, datetime, timedelta
from zoneinfo import ZoneInfo

import vk_api
from vk_api.bot_longpoll import VkBotEventType, VkBotLongPoll
from vk_api.keyboard import VkKeyboard
from vk_api.utils import get_random_id

import database
from ai_processing import parse_text_to_json, parse_voice_to_json
from keyboards import (
    get_draft_keyboard,
    get_event_card_keyboard,
    get_main_keyboard,
    get_week_calendar,
)
from time_utils import (
    get_day_bounds,
    get_user_weekday,
    offset_to_timezone,
    str_to_ts,
    ts_to_str,
)

load_dotenv()

TOKEN = os.environ["VK_TOKEN"]
GROUP_ID = 244321584


base = database.Database()

vk_session = vk_api.VkApi(token=TOKEN)
vk = vk_session.get_api()
longpoll = VkBotLongPoll(vk_session, GROUP_ID)

sessions = {}

kb = VkKeyboard(one_time=False)

print("Бот запущен")

for event in longpoll.listen():
    if event.type == VkBotEventType.MESSAGE_NEW:
        msg = event.object.message
        user_id = msg["from_id"]
        text = msg.get("text", "").strip()
        attachments = msg.get("attachments", [])
        audio_url = None
        if user_id not in sessions:
            sessions[user_id] = {"step": None}

        if text == "📅 Календарь":
            sessions[user_id] = {"step": None}
            tz = base.users.get_timezone(user_id)
            today = datetime.now(ZoneInfo(tz)).date()
            vk.messages.send(
                peer_id=user_id,
                message="📅 Выберите день недели:",
                keyboard=get_week_calendar(today),
                random_id=get_random_id()
            )  
        elif text == "➕ Добавить задачу":
            sessions[user_id] = {"step": None}
            vk.messages.send(
                peer_id=user_id,
                message="Введите текст или отправте голосовое:",
                keyboard=get_main_keyboard(),
                random_id=get_random_id(),
            )
        elif text == "🌍 Часовой пояс":
            current_tz = base.users.get_timezone(user_id)
            sessions[user_id] = {"step": "set_timezone"}
            vk.messages.send(
                peer_id=user_id,
                message=(
                    f"🌍 Текущий пояс: {current_tz}\n\n"
                    f"Введите разницу во времени с Москвой (число от -1 до +9, например: 0, +2 или -1):"
                ),
                keyboard=get_main_keyboard(),
                random_id=get_random_id(),
            )

        elif sessions[user_id]["step"] == None:
            users_weekday = get_user_weekday(base.users.get_timezone(user_id=user_id))
            now = datetime.now(ZoneInfo(base.users.get_timezone(user_id=user_id)))
            for att in attachments:
                if att.get("type") == "audio_message":
                    audio_url = att["audio_message"]["link_mp3"]
                    txtt = parse_voice_to_json(audio_url=audio_url, current_dt_str=now, day_of_week=users_weekday)
                    sessions[user_id] = {
                        "step": "adding",
                        "text": txtt["note"],
                        "event_at": txtt["event_at"],
                        "remind_at": txtt["remind_at"],
                    }
                    vk.messages.send(
                        peer_id=user_id,
                        message=f"Текст: {txtt['note']}\n Дата и время: {txtt['event_at']}\n Напомнить: {txtt['remind_at']}",
                        keyboard=get_draft_keyboard(),
                        random_id=get_random_id(),
                    )
                    break
            else:
                
                txtt = parse_text_to_json(text=text, current_dt_str=now, day_of_week=users_weekday)
                sessions[user_id] = {
                    "step": "adding",
                    "text": txtt["note"],
                    "event_at": txtt["event_at"],
                    "remind_at": txtt["remind_at"],
                }
                vk.messages.send(
                    peer_id=user_id,
                    message=f"Текст: {txtt['note']}\n Дата и время: {txtt['event_at']}\n Напомнить: {txtt['remind_at']}",
                    keyboard=get_draft_keyboard(),
                    random_id=get_random_id(),
                )
        elif sessions[user_id]["step"] == "set_timezone":
            new_tz = offset_to_timezone(text)
            if not new_tz:
                vk.messages.send(
                    peer_id=user_id,
                    message="⚠️ Введите целое число от -1 до +9 (разница с Москвой, например: 0, +2, +5):",
                    random_id=get_random_id(),
                )
                continue
            base.users.edit(user_id, new_tz)
            sessions[user_id] = {"step": None}
            vk.messages.send(
                peer_id=user_id,
                message=f"✅ Часовой пояс обновлён: {new_tz}",
                keyboard=get_main_keyboard(),
                random_id=get_random_id(),
            )
        

    elif event.type == VkBotEventType.MESSAGE_EVENT:
        user_id = event.object.user_id
        peer_id = event.object.peer_id
        cmid = event.object.conversation_message_id
        payload = event.object.payload

        vk.messages.sendMessageEventAnswer(
            event_id=event.object.event_id,
            user_id=user_id,
            peer_id=peer_id
        )

        cmd = payload.get("cmd")

        if cmd in ("week_prev", "week_next"):
            monday = date.fromisoformat(payload["monday"])
            new_monday = monday - timedelta(days=7) if cmd == "week_prev" else monday + timedelta(days=7)

            vk.messages.edit(
                peer_id=peer_id,
                conversation_message_id=cmid,
                message="📅 Выберите день недели:",
                keyboard=get_week_calendar(new_monday)
            )

        elif cmd == "pick_day":
            picked = date.fromisoformat(payload["date"])
            tz = base.users.get_timezone(user_id)
            start_ts, end_ts = get_day_bounds(picked.year, picked.month, picked.day, tz)
            notes = base.events.get_by_period(user_id, start_ts, end_ts)
            if not notes:
                vk.messages.send(
                    peer_id=user_id,
                    message=f"📅 На {picked.strftime('%d.%m.%Y')} задач нет.",
                    keyboard=get_main_keyboard(),
                    random_id=get_random_id(),
                )
            else:
                vk.messages.send(
                    peer_id=user_id,
                    message=f"📅 Задачи на {picked.strftime('%d.%m.%Y')}:\n",
                    keyboard=get_main_keyboard(),
                    random_id=get_random_id(),
                )
                for n in notes:
                    state = "✅"
                    if not n["is_complited"]:
                        state = "❌"
                    vk.messages.send(
                        peer_id=user_id,
                        message=f"• {ts_to_str(n['event_at'], tz)[-5:]} — {n['note']}  " + state,
                        keyboard=get_event_card_keyboard(n["id"], n["is_complited"]),
                        random_id=get_random_id(),
                    )

        elif cmd == "save":
            if user_id in sessions and sessions[user_id]['step'] == "adding":
                base.events.add(
                    user_id=user_id,
                    event_at=str_to_ts(sessions[user_id]["event_at"]),
                    note=sessions[user_id]["text"],
                    remind_at=str_to_ts(sessions[user_id]["remind_at"]),
                )
                vk.messages.edit(
                    peer_id=peer_id,
                    conversation_message_id=cmid,
                    message=(
                        f"✅ Задача сохранена!\n\n"
                        f"Текст: {sessions[user_id]['text']}\n"
                        f"Дата и время: {sessions[user_id]['event_at']}\n"
                        f"Напомнить: {sessions[user_id]['remind_at']}"
                    ),
                    keyboard=get_main_keyboard(),
                )
                sessions[user_id] = {"step": None}
            else:
                vk.messages.send(
                    peer_id=user_id,
                    message="Произошла ошибка",
                    keyboard=get_main_keyboard(),
                    random_id=get_random_id(),
                )

        if cmd == "ev_done" or cmd == "ev_cancel":
            event_id = payload["id"]
            base.events.edit(
                id=event_id, user_id=user_id, is_complited=cmd == "ev_done"
            )
            rows = base.events.find(id=event_id, user_id=user_id)
            if rows:
                state = "✅"
                if not rows[0]["is_complited"]:
                    state = "❌"
                vk.messages.edit(
                    peer_id=peer_id,
                    conversation_message_id=cmid,
                    message=f"• {ts_to_str(rows[0]['event_at'], tz)[-5:]} — {rows[0]['note']}  "
                    + state,
                    keyboard=get_event_card_keyboard(n["id"], rows[0]["is_complited"]),
                )
        if cmd == "ev_del":
            event_id = payload["id"]
            base.events.edit(
                id=event_id, user_id=user_id, is_complited=cmd == "ev_done"
            )
            rows = base.events.find(id=event_id, user_id=user_id)
            if rows:
                state = "- Удалено"
                vk.messages.edit(
                    peer_id=peer_id,
                    conversation_message_id=cmid,
                    message=f"• {ts_to_str(rows[0]['event_at'], tz)[-5:]} — {rows[0]['note']}  "
                    + state,
                    keyboard=VkKeyboard.get_empty_keyboard(),
                )
            base.events.remove(id=event_id, user_id=user_id)
                