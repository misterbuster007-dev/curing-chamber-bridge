# Curing Chamber Telemetry Bridge

Install this repository from **Settings → Marketplace → Add from link**. Open the integration setup and enter a pairing code from **Curing Chamber → Account → Chamber settings → Connect Home Assistant**. Back in Curing Chamber, choose the sensors for each chamber.

The integration reads temperature and humidity sensor entities already available in Home Assistant and publishes their names, readings, and observation times to Curing Chamber. It does not operate switches or require a Home Assistant access token. Home Assistant must be running and able to reach Curing Chamber.
