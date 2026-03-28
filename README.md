# Sends an email with the current Octopus Greener Nights forecast and optionally logs to a file
#
# The Octopus data looks to be updated somewhere between 07:10 and 07:40 each morning, so something like this in cron.d should work each day
#
# 45 7 * * * root <path to file>/octopus_greener_nights_lj.py
#
# The script creates a file to remember the date of the latest download so it will silently exit once it's sent that day's information
