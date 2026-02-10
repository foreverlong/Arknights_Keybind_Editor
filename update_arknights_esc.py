import winreg
import json

REG_PATH = r"Software\\Hypergryph\\Arknights"
NEW_KEY = "keySpace"  # 这里改成你想要的键位


def is_keyboard_setting(name: str) -> bool:
    return name.startswith("KEYBOARD_SETTING_")


def decode_reg_bytes(data: bytes) -> str:
    if data and data[-1] == 0:
        data = data[:-1]
    return data.decode("utf-8", errors="ignore")


def encode_reg_bytes(text: str) -> bytes:
    return text.encode("utf-8") + b"\x00"


def update_esc_key(value_text: str, new_key: str) -> str:
    obj = json.loads(value_text)
    if "ESC" not in obj:
        raise KeyError("未找到 ESC 字段")
    if "keyId" not in obj["ESC"]:
        raise KeyError("ESC 下未找到 keyId 字段")
    obj["ESC"]["keyId"] = new_key
    return json.dumps(obj, ensure_ascii=False, separators=(",", ":"))


def main():
    with winreg.OpenKey(winreg.HKEY_CURRENT_USER, REG_PATH, 0, winreg.KEY_READ | winreg.KEY_SET_VALUE) as key:
        index = 0
        updated = False
        while True:
            try:
                value_name, value_data, value_type = winreg.EnumValue(key, index)
            except OSError:
                break
            index += 1

            if not is_keyboard_setting(value_name):
                continue
            if value_type != winreg.REG_BINARY:
                continue

            text = decode_reg_bytes(value_data)
            try:
                new_text = update_esc_key(text, NEW_KEY)
            except Exception:
                continue

            winreg.SetValueEx(key, value_name, 0, winreg.REG_BINARY, encode_reg_bytes(new_text))
            print(f"已更新：{value_name} -> ESC.keyId = {NEW_KEY}")
            updated = True

        if not updated:
            print("未找到可更新的 KEYBOARD_SETTING_* 或 ESC 字段。")


if __name__ == "__main__":
    main()
