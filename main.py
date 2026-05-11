import json
import os
import random
import sys
from threading import Thread
from time import sleep


def install(package):
        os.system(f"{sys.executable} -m pip install {package}")

try:
    import colorama
except ModuleNotFoundError:
    install('colorama')

try:
    import requests
except ModuleNotFoundError:
    install('requests')

try:
    from fuzzywuzzy import fuzz
except ModuleNotFoundError:
    install('fuzzywuzzy')
    install('python-Levenshtein-wheels')

colorama.init(autoreset=True)
tokens = open('tokens.txt', 'r').read().split('\n')


def install(package):
        os.system(f"{sys.executable} -m pip install {package}")

with open('config.json', 'r') as file:
    data = json.load(file)
    get_messages_channels = data['get_messages_channels']
    send_messages_channels = data['send_messages_channels']


def start() -> None:
    os.system("cls") 
    print(colorama.Fore.BLUE + '|   INFO  |: Discord responder has been started')

    dictionary = {}
    for channel_id in get_messages_channels:
        name = f'channel_{channel_id}_last_message'
        dictionary[name] = ""
    update_json('config.json', dictionary)


def quit() -> None:
    print(colorama.Fore.BLUE + '|   INFO  |: Press ENTER to EXIT')
    input()


def token_formatter(token: str, part:int=6) -> str:
    return token[0:part] + '...' + token[(len(token)-part):]


def status_code_message_handler(status_code: int, token:str) -> None:
    if status_code == 200:
        print(colorama.Fore.GREEN + '| SUCCESS |:', f'Message succesfully sended. Token: {token_formatter(token)}')
    elif status_code == 400:
        print(colorama.Fore.RED + '|  ERROR  |:', f'Bad request. Token: {token_formatter(token)}')
    elif status_code == 401:
        print(colorama.Fore.RED + '|  ERROR  |:', f'The authorization header was missing or invalid. Token: {token_formatter(token)}')
    elif status_code == 403:
        print(colorama.Fore.RED + '|  ERROR  |:', f'The authorization token you passed did not have permission to the resource. Token: {token_formatter(token)}')
    elif status_code == 404:
        print(colorama.Fore.RED + '|  ERROR  |:', f'The resource at the location specified doesn`t exist. Token: {token_formatter(token)}')
    elif status_code == 429:
        print(colorama.Fore.RED + '|  ERROR  |:', f'Too many requests, rate limited. Token: {token_formatter(token)}')


def send_reply_message(token: str, channel_id: int, reply_to: dict, message: str) -> int:
    url = f'https://discord.com/api/v9/channels/{channel_id}/messages'
    data = { 
        "content": message, 
        "message_reference": reply_to 
    }
    header = { "authorization": token }

    request = requests.post(url, json=data, headers=header)

    status_code_message_handler(request.status_code, token)
    return request.status_code


def get_messages(token: str, channel_id: int) -> dict: # max 50 messages
    url = f'https://discord.com/api/v9/channels/{channel_id}/messages'
    header = { "authorization": token }
    request = requests.get(url, headers=header)

    return json.loads(request.text)


def get_last_message(messages: dict) -> dict:
    try:
        return messages[0]
    except:
        return None


def get_last_message_from_json(channel_id: int) -> str:
    try:
        with open('config.json', 'r') as file:
            data = json.load(file)
            return data[f'channel_{channel_id}_last_message']
    except:
        pass


def save_last_message(channel_id: int, message:str) -> bool:
    dictionary = {}
    with open('config.json', 'r') as file:
        data = json.load(file)
        dictionary = data
        file.close()
    
    dictionary[f'channel_{channel_id}_last_message'] = message

    with open('config.json', 'w') as file:
        json.dump(dictionary, file, indent=2)


def get_guild_id(token: str, channel_id:int) -> int:
    url = f'https://discord.com/api/v9/channels/{channel_id}'
    header = { "authorization": token }

    request = requests.get(url, headers=header)

    channel = json.loads(request.text)
    return channel['guild_id']


def get_reference_message(message: dict) -> dict or None:
    try:
        return message['referenced_message']
    except:
        return None


def get_message_pairs(token: str, channel_id: int) -> dict:
    messages = get_messages(token=token, channel_id=channel_id)
    message_pairs = {}

    for message in messages:
        referenced_message = get_reference_message(message=message)
        if referenced_message != None:
            message_pairs[referenced_message['content']] = message['content']
            
    return message_pairs


def get_message_pairs_from_json() -> dict:
    try:
        with open('message_pairs.json', 'r') as file:
            return json.load(file)
    except:
        pass


def check_message_pairs() -> None:
    while True:
        for channel_id in get_messages_channels:
            message_pairs = get_message_pairs(token=tokens[0], channel_id=channel_id)
            messages = list(message_pairs.keys())
            last_message = get_last_message(messages)
            messages_from_json = list(get_message_pairs_from_json().keys())
            if not last_message in messages_from_json:
                try:
                    message_pair = { last_message: message_pairs[last_message] }
                    update_json('message_pairs.json', message_pair)
                except:
                    pass
        sleep(1)
                

def update_json(file_name: str, new_data: dict) -> dict:
    if not os.path.exists('message_pairs.json'):
        with open('message_pairs.json', 'w') as file:
            file.write('{}')

    with open(file_name, 'r') as file:
        data = json.load(file)

        keys = list(new_data.keys())
        values = list(new_data.values())

        for i in range(len(keys)):
            data[keys[i]] = values[i]
        
        new_data = data
        file.close()

    with open(file_name, 'w') as file:
        json.dump(new_data, file, indent=2)

    print(colorama.Fore.CYAN + '|  INFO   |:', f'JSON file {file_name} was succesfully updated')

    return new_data


def on_message() -> None:
    while True:
        channels_id = get_messages_channels + send_messages_channels
        for channel_id in channels_id:
            last_message = get_last_message(get_messages(tokens[0], channel_id))
            last_message_from_json = get_last_message_from_json(channel_id)
            try:
                if last_message['content'] != last_message_from_json:
                    save_last_message(channel_id, last_message['content'])
                    on_message_handler(last_message)
            except:
                pass
        sleep(1)


def on_message_handler(message: dict):
    guild_id = get_guild_id(tokens[0], message['channel_id'])
    print(colorama.Fore.GREEN + '| NEW MSG |:',  f'Message recieved -> "{message["content"]}"')
    message_pairs = get_message_pairs_from_json()
    messages = message_pairs.keys()
    reply_to = {
            "message_id": message['id'],
            "channel_id": message['channel_id'],
            "guild_id": guild_id
    }
    for key in messages:
        if fuzz.WRatio(key, message['content']) >= 80:
            send_reply_message(token=random.choice(tokens), channel_id=message['channel_id'], reply_to=reply_to, message=message_pairs[key])
            print(colorama.Fore.GREEN + '| SUCCESS |:', f'Message was sended to channel with ID: {message["channel_id"]}. Message content -> {message_pairs[key]}')



def main() -> None:
    start()
    Thread(target=on_message).start()
    Thread(target=check_message_pairs).start()


if __name__ == '__main__':
    main()
