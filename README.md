# Curing Chamber Telemetry Bridge

Publish temperature and humidity from Home Assistant to Curing Chamber without running a separate bridge process.

<!-- marketplace-hide-start -->
[Open in Home Assistant Marketplace](https://my.home-assistant.io/redirect/marketplace_repository/?owner=misterbuster007-dev&repository=curing-chamber-bridge&category=integration)

Install this repository from **Settings → Marketplace → Add from link**. Open the integration setup and enter a pairing code from **Curing Chamber → Account → Chamber settings → Connect Home Assistant**. Back in Curing Chamber, choose the sensors for each chamber.
<!-- marketplace-hide-end -->

The integration reads temperature and humidity sensor entities already available in Home Assistant and publishes their names, readings, and observation times to Curing Chamber. It does not operate switches or require a Home Assistant access token. Home Assistant must be running and able to reach Curing Chamber.
