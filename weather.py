#!/usr/bin/env python3
"""Fetch and display the current weather for a given city.
获取并显示指定城市的当前天气。

Uses the free Open-Meteo API (https://open-meteo.com):
使用免费的 Open-Meteo API (https://open-meteo.com)：
  - No API key required
    无需 API 密钥
  - Only the Python standard library is used
    仅使用 Python 标准库

Usage:
用法：
    python weather.py "London"
    python weather.py "New York"
    python weather.py
"""

# Standard library imports
# 标准库导入
import json  # Parse JSON responses
             # 解析 JSON 响应
import sys   # Read command-line arguments and exit codes
             # 读取命令行参数与退出码
from urllib.parse import urlencode  # Build URL query strings
                                    # 构建 URL 查询字符串
from urllib.request import urlopen  # Perform HTTP requests
                                    # 发起 HTTP 请求
from urllib.error import URLError, HTTPError  # Handle network errors
                                              # 处理网络错误

# API endpoints
# API 端点

# Geocoding API: converts a city name to geographic coordinates
# 地理编码 API：将城市名转换为地理坐标
GEOCODE_URL = "https://geocoding-api.open-meteo.com/v1/search"

# Forecast API: returns current weather data for given coordinates
# 天气预报 API：返回给定坐标的当前天气数据
FORECAST_URL = "https://api.open-meteo.com/v1/forecast"

# Mapping of WMO weather interpretation codes to descriptions
# WMO 天气解释代码到描述的映射表
# Reference: https://open-meteo.com/en/docs
WEATHER_CODES = {
    0: "Clear sky",                       # 晴空
    1: "Mainly clear",                    # 基本晴朗
    2: "Partly cloudy",                   # 多云
    3: "Overcast",                        # 阴天
    45: "Fog",                            # 雾
    48: "Depositing rime fog",            # 雾凇
    51: "Light drizzle",                  # 小毛毛雨
    53: "Moderate drizzle",               # 中毛毛雨
    55: "Dense drizzle",                  # 大毛毛雨
    56: "Light freezing drizzle",         # 小冻毛毛雨
    57: "Dense freezing drizzle",         # 大冻毛毛雨
    61: "Slight rain",                    # 小雨
    63: "Moderate rain",                  # 中雨
    65: "Heavy rain",                     # 大雨
    66: "Light freezing rain",            # 小冻雨
    67: "Heavy freezing rain",            # 大冻雨
    71: "Slight snow fall",               # 小雪
    73: "Moderate snow fall",             # 中雪
    75: "Heavy snow fall",                # 大雪
    77: "Snow grains",                    # 米雪
    80: "Slight rain showers",            # 小阵雨
    81: "Moderate rain showers",          # 中阵雨
    82: "Violent rain showers",           # 暴雨
    85: "Slight snow showers",            # 小阵雪
    86: "Heavy snow showers",             # 大阵雪
    95: "Thunderstorm",                   # 雷暴
    96: "Thunderstorm with slight hail",  # 雷暴伴小冰雹
    99: "Thunderstorm with heavy hail",   # 雷暴伴大冰雹
}


def fetch_json(url, params):
    """Perform a GET request and return the parsed JSON response.
    发起 GET 请求并返回解析后的 JSON 响应。
    """
    # Encode the parameters dict into a URL query string
    # 将参数字典编码为 URL 查询字符串
    query = urlencode(params)

    # Send the request with a 10-second timeout; decode and parse the response
    # 以 10 秒超时发送请求；解码并解析响应
    with urlopen(f"{url}?{query}", timeout=10) as response:
        return json.loads(response.read().decode("utf-8"))


def geocode_city(city):
    """Resolve a city name to coordinates and metadata.
    将城市名解析为坐标及相关元数据。
    """
    # Query the geocoding API for the best-matching city
    # 向地理编码 API 查询最匹配的城市
    data = fetch_json(GEOCODE_URL, {"name": city, "count": 1, "language": "en"})

    # Extract the results list; return None if the city was not found
    # 提取结果列表；若未找到城市则返回 None
    results = data.get("results")
    if not results:
        return None

    # Take the first (highest-confidence) result and build a location dict
    # 取第一个（置信度最高的）结果，构建位置字典
    top = results[0]
    return {
        "name":      top.get("name"),        # City name
                                             # 城市名
        "country":   top.get("country", ""), # Country name
                                             # 国家名
        "latitude":  top["latitude"],        # Latitude
                                             # 纬度
        "longitude": top["longitude"],       # Longitude
                                             # 经度
    }


def get_weather(latitude, longitude):
    """Fetch current weather for the given coordinates.
    获取给定坐标的当前天气。
    """
    # Request current weather metrics from the forecast API
    # 向天气预报 API 请求当前天气指标
    data = fetch_json(
        FORECAST_URL,
        {
            "latitude":  latitude,   # Latitude
                                     # 纬度
            "longitude": longitude,  # Longitude
                                     # 经度
            # Metrics: temperature, humidity, feels-like temp, wind speed, weather code
            # 指标：气温、湿度、体感温度、风速、天气代码
            "current": (
                "temperature_2m,relative_humidity_2m,"
                "apparent_temperature,wind_speed_10m,weather_code"
            ),
            "timezone": "auto",  # Auto-detect the city's local timezone
                                 # 自动检测城市本地时区
        },
    )

    # Return the current observation dict and its unit labels
    # 返回当前观测字典及其单位标签
    return data.get("current", {}), data.get("current_units", {})


def display_weather(location, current, units):
    """Print the weather report in a readable format.
    以可读格式打印天气报告。
    """
    # Map the WMO weather code to a human-readable condition string
    # 将 WMO 天气代码映射为可读的天气描述字符串
    code = current.get("weather_code")
    description = WEATHER_CODES.get(code, "Unknown")

    # Build a display name such as "London, United Kingdom"
    # 构建显示名称，如 "London, United Kingdom"
    place = location["name"]
    if location["country"]:
        place += f", {location['country']}"

    # Read unit labels returned by the API, with fallback defaults
    # 从 API 响应中读取单位标签，并提供回退默认值
    temp_unit     = units.get("temperature_2m",       "°C")
    wind_unit     = units.get("wind_speed_10m",       "km/h")
    humidity_unit = units.get("relative_humidity_2m", "%")

    # Output the formatted weather report to stdout
    # 向标准输出打印格式化的天气报告
    print(f"\nWeather for {place}")
    print("-" * (12 + len(place)))
    print(f"Condition:     {description}")
    print(f"Temperature:   {current.get('temperature_2m')}{temp_unit}")
    print(f"Feels like:    {current.get('apparent_temperature')}{temp_unit}")
    print(f"Humidity:      {current.get('relative_humidity_2m')}{humidity_unit}")
    print(f"Wind speed:    {current.get('wind_speed_10m')} {wind_unit}")
    print(f"Observed at:   {current.get('time', 'N/A')}\n")


def main():
    """Program entry point.
    程序入口点。
    """
    # Accept a city name from the command line, or prompt the user interactively
    # 从命令行接受城市名，或提示用户交互输入
    if len(sys.argv) > 1:
        city = " ".join(sys.argv[1:])  # Join multiple args for multi-word city names
                                        # 拼接多个参数以支持含空格的城市名
    else:
        city = input("Enter a city name: ").strip()

    # Exit with an error message if no city name was provided
    # 若未提供城市名则打印错误消息并退出
    if not city:
        print("Error: no city name provided.")
        sys.exit(1)

    try:
        # Step 1 — Resolve the city name to geographic coordinates
        # 第 1 步 — 将城市名解析为地理坐标
        location = geocode_city(city)
        if location is None:
            print(f"Error: could not find a city named '{city}'.")
            sys.exit(1)

        # Step 2 — Fetch current weather for the resolved coordinates
        # 第 2 步 — 获取解析后坐标的当前天气
        current, units = get_weather(location["latitude"], location["longitude"])
        if not current:
            print("Error: weather data is unavailable for this location.")
            sys.exit(1)

        # Step 3 — Render and print the weather report
        # 第 3 步 — 渲染并打印天气报告
        display_weather(location, current, units)

    except (URLError, HTTPError) as exc:
        # Network-level or HTTP error from the API call
        # API 调用产生的网络层或 HTTP 错误
        print(f"Network error: {exc}")
        sys.exit(1)

    except (KeyError, ValueError) as exc:
        # Unexpected data structure in the API response
        # API 响应中意外的数据结构
        print(f"Error parsing weather data: {exc}")
        sys.exit(1)


# Execute main() only when this script is run directly, not when imported
# 仅在直接运行本脚本时执行 main()，作为模块导入时不执行
if __name__ == "__main__":
    main()
