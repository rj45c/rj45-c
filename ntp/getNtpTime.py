import ntplib
from datetime import datetime, timezone, timedelta
import zoneinfo

# ===================== 中国权威NTP服务器列表（优先级从高到低） =====================
CHINA_TOP_NTP_SERVERS = [
    "ntp.ntsc.ac.cn",        # 国家授时中心（中科院，北斗+原子钟，最高权威）
    "ntp.aliyun.com",        # 阿里云（国内速度最快，北斗同源）
    "ntp.tencent.com",       # 腾讯云（稳定可靠，北斗授时）
    "ntp.sjtu.edu.cn",       # 上海交大（教育网高精度）
    "ntp1.ntsc.ac.cn",       # 国家授时中心备用
    "time.edu.cn",           # 教育网核心服务器
    "ntp2.aliyun.com",       # 阿里云备用节点
]

# 全局缓存：记录上一次的精准时间戳，用于【防时间回退】
_last_precise_timestamp = 0.0

def get_ntp_time(target_timezone: str = "Asia/Shanghai"):
    """
    【金融级/电商级】获取高精度NTP标准时间（自动容错 + 防时间回退 + 时区转换）
    时间来源：中国权威时钟服务器，不依赖本机时间
    :param target_timezone: 目标时区，例如 Asia/Shanghai、UTC、Europe/London
    :return: 标准时间结构体（含UTC时间、时区时间、防回退标记）
    """
    global _last_precise_timestamp

    # 创建NTP客户端
    client = ntplib.NTPClient()
    best_response = None
    used_server = None

    # 自动轮询可用服务器
    for server in CHINA_TOP_NTP_SERVERS:
        try:
            resp = client.request(server, timeout=1.0, version=3)
            best_response = resp
            used_server = server
            break
        except Exception:
            continue

    if not best_response:
        raise Exception("所有中国权威NTP服务器均连接失败，请检查网络")

    # 提取NTP核心数据
    resp = best_response
    ntp_time = resp.tx_time
    offset_sec = resp.offset
    delay_sec = resp.delay

    # ===================== 【金融级核心】防时间回退（单调递增） =====================
    is_time_rollback_protected = False
    original_ntp_time = ntp_time

    if ntp_time < _last_precise_timestamp:
        ntp_time = _last_precise_timestamp + 0.001
        is_time_rollback_protected = True

    _last_precise_timestamp = ntp_time

    # 构建UTC标准时间
    utc_dt = datetime.fromtimestamp(ntp_time, tz=timezone.utc)

    # 转换目标时区
    try:
        tz = zoneinfo.ZoneInfo(target_timezone)
    except Exception:
        tz = timezone(timedelta(hours=8))

    target_dt = utc_dt.astimezone(tz)
    local_dt = datetime.now().astimezone()

    # 格式化输出
    format_str = "%Y-%m-%d %H:%M:%S.%f"

    return {
        "ntp_server": used_server,
        "precision_level": "纳秒基准 → 微秒服务 → 毫秒客户端",
        "time_offset_ms": round(offset_sec * 1000, 2),
        "network_delay_ms": round(delay_sec * 1000, 2),
        "is_precise": abs(offset_sec) < 0.05,

        # 金融级防回退标记
        "is_rollback_protected": is_time_rollback_protected,
        "original_ntp_timestamp": round(original_ntp_time, 3),
        "final_ntp_timestamp": round(ntp_time, 3),

        # 标准时间
        "utc_standard_time": utc_dt.strftime(format_str)[:-3],
        "target_timezone": target_timezone,
        "target_time": target_dt.strftime(format_str)[:-3],
        "local_device_time": local_dt.strftime(format_str)[:-3],
    }

# ===================== 测试调用 =====================
if __name__ == "__main__":
    time_info = get_ntp_time("Asia/Shanghai")

    print("=" * 60)
    print("🔥 金融级高精度NTP时间结果")
    print("=" * 60)
    for k, v in time_info.items():
        print(f"{k:<25} = {v}")