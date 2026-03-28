#!/usr/bin/python3

# octopus_greener_nights_lj.py v1.0
# LJ 28Mar2026
#
# Sends an email with the current Octopus Greener Nights forecast and optionally logs to a file
#
# The Octopus data looks to be updated somewhere between 07:10 and 07:40 each morning, so something like this in cron.d should work each day
#
# 45 7 * * * root <path to file>/octopus_greener_nights_lj.py
#
# The script creates a file to remember the date of the latest download so it will silently exit once it's sent that day's information


# Set to where you want the script to remember the last successful download
greener_nights_latest_day_file = '/root/greener_nights_latest_day'

# If you want the script to log the information every time it tries to download the data, set a path/filename here, e.g. '/var/log/greener_nights.log'
log_file = ''

# Set the from address f you want the cript to send a daily email, e.g. 'Greener Nights Daemon <octopus-daemon@my-domain>'
#msg_from = 'Greener Nights Daemon <octopus-daemon@my-domain>'
msg_from = ''

# Set your email address, e.g. 'joe@bloggs.com'
msg_to = ''




import os
import requests
import json
import smtplib
import time
from datetime import datetime, timedelta
from email.message import EmailMessage

if os.path.exists(greener_nights_latest_day_file):
    f = open(greener_nights_latest_day_file, "r")
    greener_latest_day = f.readline().rstrip()
    f.close()
else:
    greener_latest_day = ""

today = datetime.now().strftime("%d/%m")
tomorrow = (datetime.now() + timedelta(days = 1)).strftime("%Y-%m-%d")

if greener_latest_day == today:
    # Have already downloaded today's data so exit
    exit(1);

url="https://api.backend.octopus.energy/v1/graphql/"

try:
    data = requests.get(url, timeout=6, params={'query': 'query GreennessForecast { greenerNightsForecast { date isGreenerNight greennessScore greennessIndex } }'})

except Exception as e:
    print("Error:\n%s\n%s\n%s\n" % (type(e), e.args, e))
    exit(1)

if data.status_code != 200:
    print("Download errored: %s %s\n\n" % (data.status_code, data.reason))
    exit(1);

jdata = data.json()

idx = 0
dow = ["U", "M", "T", "W", "H", "F", "S"]

for entry in jdata["data"]["greenerNightsForecast"]:

    # Debug: un-rem to print all data
    #datefmt = datetime.strptime(entry["date"], "%Y-%m-%d").strftime("%d/%m")
    #print("%s %s %s %s. " % (datefmt, entry["greennessScore"], entry["greennessIndex"], entry["isGreenerNight"]))

    if idx == 0:
        datefirst = datetime.strptime(entry["date"], "%Y-%m-%d").strftime("%d/%m")
        text = "Octopus Greener Night tonight: %s (%s%s)\n\nRest of week:\n" % ("YES!" if entry["isGreenerNight"] else "No", entry["greennessScore"], entry["greennessIndex"][:1])
        log_text = "Octopus Greener Night tonight: %s (%s%s) Rest of week: " % ("YES!" if entry["isGreenerNight"] else "No.", entry["greennessScore"], entry["greennessIndex"][:1])
        today_forecast = "YES!" if entry["isGreenerNight"] else "No"
        first_greener = "today" if entry["isGreenerNight"] else "None!"
    else:
        text += "%s: %s(%s%s)\n" % (datetime.strptime(entry["date"], "%Y-%m-%d").strftime("%a"), "Yes "if entry["isGreenerNight"] else "No ", entry["greennessScore"], entry["greennessIndex"][:1])
        log_text += "%s: %s%s%s, " % (dow[int(datetime.strptime(entry["date"], "%Y-%m-%d").strftime("%w"))], "Yes "if entry["isGreenerNight"] else "No ", entry["greennessScore"], entry["greennessIndex"][:1])
        if entry["isGreenerNight"] and first_greener == "None!":
            if entry["date"] == tomorrow:
                first_greener = "Tomorrow"
            else:
                first_greener = datetime.strptime(entry["date"], "%Y-%m-%d").strftime("%A")
    idx += 1

log_text = log_text[:-2] + "."

if log_file:
    f = open(log_file, "a")
    log_time = datetime.now().strftime("%a %d/%m/%y %H:%M:%S")
    f.write("%s %s\n" % (log_time, log_text))
    f.close()

# New forecast!
if greener_latest_day < datefirst:
    if msg_from and msg_to:
        msg = EmailMessage()
        msg.set_content("%s\n\n" % text)
        if today_forecast == "No":
            msg['Subject'] = ("Greener Night: %s.  First day: %s" % (today_forecast, first_greener))
        else:
            msg['Subject'] = ("Greener Night: %s" % today_forecast)
        msg['From'] = msg_from
        msg['To'] = msg_to
        s = smtplib.SMTP('localhost')
        s.send_message(msg)
        s.quit()

    f = open(greener_nights_latest_day_file, "w")
    f.write("%s" % today)
    f.close()

