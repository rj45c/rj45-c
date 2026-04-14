from netmiko import ConnectHandler
from pprint import pprint
from datetime import datetime
import pandas as pd
import os


class H3CDevice:
    """H3C 设备操作类：查看、配置、导出Excel都支持"""

    def __init__(self, device_ip, username, password):
        self.device_ip = device_ip
        self.username = username
        self.password = password

        # 日志路径
        self.log_path = f"./run_logs/{device_ip.replace('.', '_')}.log"
        os.makedirs("./run_logs/", exist_ok=True)

        # Netmiko 连接参数
        self.device = {
            "ip": device_ip,
            "username": username,
            "password": password,
            "device_type": "hp_comware",
            "timeout": 10,
            "conn_timeout": 10,
            "fast_cli": True,
            "global_delay_factor": 0.5,
            "session_log": self.log_path,
            "session_log_file_mode": "append",
        }

        self.net_connect = None

    def login(self):
        """登录设备"""
        try:
            current_time = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            with open(self.log_path, "a", encoding="utf-8") as f:
                f.write(f"\n========== 执行时间: {current_time} ==========\n")

            self.net_connect = ConnectHandler(**self.device)
            print("✅ 登录成功")
            return True
        except Exception as e:
            print(f"❌ 登录失败: {e}")
            return False

    # --------------------------
    # 【查看命令】（带 textfsm 解析）
    # --------------------------
    def send_command(self, cmd, template_path=None):
        try:
            output = self.net_connect.send_command(
                command_string=cmd,
                use_textfsm=template_path is not None,
                textfsm_template=template_path
            )
            # 确保返回的一定是列表（修复报错关键）
            return output if isinstance(output, list) else []
        except Exception as e:
            print(f"❌ 命令执行失败: {e}")
            return []

    # --------------------------
    # 【配置命令】
    # --------------------------
    def send_config(self, config_commands):
        try:
            output = self.net_connect.send_config_set(config_commands)
            self.net_connect.save_config()
            print("✅ 配置下发成功 + 已保存")
            return output
        except Exception as e:
            print(f"❌ 配置下发失败: {e}")
            return ""

    def logout(self):
        if self.net_connect:
            self.net_connect.disconnect()
            print("✅ 已断开连接")

    # --------------------------
    # 【导出Excel（修复版）】
    # --------------------------
    def export_excel(self, arp_data=None, intf_data=None):
        # 空数据保护
        arp_data = arp_data or []
        intf_data = intf_data or []

        df_arp = pd.DataFrame(arp_data)
        df_intf = pd.DataFrame(intf_data)

        if not df_intf.empty and not df_arp.empty:
            df_final = pd.merge(df_intf, df_arp, on="interface", how="left")
        elif not df_intf.empty:
            df_final = df_intf
        else:
            print("❌ 没有接口数据，无法导出")
            return

        df_final.insert(0, "switch_ip", self.device_ip)
        excel_name = f"ARP+接口_{self.device_ip.replace('.', '_')}.xlsx"
        df_final.to_excel(excel_name, index=False)
        print(f"✅ Excel 已导出: {excel_name}")


# ======================
# 调用示例
# ======================
if __name__ == "__main__":

    # 创建设备
    sw = H3CDevice(
        device_ip="1.1.1.1",
        username="zhuwei",
        password="aaa12345678"
    )

    # 登录
    sw.login()

    # 下发配置（例子）
    config = [
        "vlan 999",
        "name test_vlan"
    ]
    sw.send_config(config)

    # 执行命令（必须带 textfsm 模板）
    mac = sw.send_command("display mac-address", "./textfsm_template/h3c_display_mac_address.textfsm")
    arp = sw.send_command("display arp", "./textfsm_template/h3c_display_arp.textfsm")
    intf = sw.send_command("display interface brief", "./textfsm_template/h3c_display_interface_brief.textfsm")

    print("\n--- MAC ---")
    pprint(mac)
    print("\n--- ARP ---")
    pprint(arp)
    print("\n--- 接口 ---")
    pprint(intf)

    # 导出
    sw.export_excel(arp, intf)

    sw.logout()