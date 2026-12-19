import os
import time
import vk_api
from dotenv import load_dotenv
from vk_api.utils import get_random_id

import database
from time_utils import ts_to_str, str_to_ts

load_dotenv()
TOKEN = os.getenv("VK_TOKEN")

base = database.Database()
vk_session = vk_api.VkApi(token=TOKEN)
vk = vk_session.get_api()

while True:
    try:
        now_ts = int(time.time())
        due_events = base.events.events_to_notify(now_ts)
        print(due_events, now_ts, ts_to_str(now_ts), str_to_ts("19-12-26 6-17"))
        for ev in due_events:
            user_id = ev["user_id"]
            tz = ev["timezone"]
            event_time = ts_to_str(ev["event_at"], tz)

            message_text = (
                f"⏰ Напоминание!\n\n📌 {ev['note']}\n🕒 Начало: {event_time}"
            )

            vk.messages.send(
                peer_id=user_id,
                message=message_text,
                random_id=get_random_id(),
            )
            base.events.edit(id=ev["id"], user_id=user_id, is_reminded=1)

    except Exception as e:
        print(f"{e}")

    time.sleep(10)
