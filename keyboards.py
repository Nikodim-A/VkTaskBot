from datetime import date, timedelta
from vk_api.keyboard import VkKeyboard, VkKeyboardColor

WEEKDAYS = ["Пн", "Вт", "Ср", "Чт", "Пт", "Сб", "Вс"]


def get_week_calendar(base_date: date) -> str:
    monday = base_date - timedelta(days=base_date.weekday())
    sunday = monday + timedelta(days=6)

    kb = VkKeyboard(inline=True)

    kb.add_callback_button(
        "⬅️",
        color=VkKeyboardColor.SECONDARY,
        payload={"cmd": "week_prev", "monday": monday.isoformat()},
    )
    kb.add_callback_button(
        f"{monday.strftime('%d.%m')} – {sunday.strftime('%d.%m')}",
        color=VkKeyboardColor.PRIMARY,
        payload={"cmd": "ignore"},
    )
    kb.add_callback_button(
        "➡️",
        color=VkKeyboardColor.SECONDARY,
        payload={"cmd": "week_next", "monday": monday.isoformat()},
    )
    kb.add_line()

    for i in range(7):
        day_date = monday + timedelta(days=i)
        label = f"{WEEKDAYS[i]} {day_date.day:02d}"
        kb.add_callback_button(
            label=label,
            color=VkKeyboardColor.SECONDARY,
            payload={"cmd": "pick_day", "date": day_date.isoformat()},
        )
        if i == 3:
            kb.add_line()

    return kb.get_keyboard()


def get_main_keyboard() -> str:
    kb = VkKeyboard(one_time=False)
    kb.add_button("🌍 Часовой пояс", color=VkKeyboardColor.SECONDARY)
    kb.add_button("📅 Календарь", color=VkKeyboardColor.PRIMARY)
    kb.add_line()
    kb.add_button("➕ Добавить задачу", color=VkKeyboardColor.POSITIVE)
    return kb.get_keyboard()


def get_draft_keyboard() -> str:
    kb = VkKeyboard(inline=True)
    kb.add_callback_button(
        "✅ Сохранить", color=VkKeyboardColor.POSITIVE, payload={"cmd": "save"}
    )
    return kb.get_keyboard()


def get_event_card_keyboard(event_id: int, is_complited: int) -> str:
    kb = VkKeyboard(inline=True)
    if not is_complited:
        kb.add_callback_button(
            "✅ Выполнено",
            color=VkKeyboardColor.POSITIVE,
            payload={"cmd": "ev_done", "id": event_id},
        )
    else:
        kb.add_callback_button(
            "↩️ Отмена",
            color=VkKeyboardColor.SECONDARY,
            payload={"cmd": "ev_cancel", "id": event_id},
        )
    kb.add_callback_button(
        "🗑 Удалить",
        color=VkKeyboardColor.NEGATIVE,
        payload={"cmd": "ev_del", "id": event_id},
    )

    return kb.get_keyboard()
