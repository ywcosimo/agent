import requests
def get_weather(city: str) -> str:
    url = f"https://wttr.in/{city}?format=j1"
    try:
        res = requests.get(url)
        res.raise_for_status()
        data = res.json()
        current_condition = data['current_condition'][0]
        print(current_condition.keys)
        weather_desc = current_condition['weatherDesc'][0]['value']
        temp_c  =current_condition['temp_C']
        return f"{city}当前天气:{weather_desc},气温{temp_c}摄氏度"
    except requests.exceptions.RequestException as e:
        return f"错误：查询天气时遇到网络问题 - {e}"
    except (KeyError,IndexError) as e:
        return f"错误：解析天气数据失败，可能是城市名称无效 - {e}"

