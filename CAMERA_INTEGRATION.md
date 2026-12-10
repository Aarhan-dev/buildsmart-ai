# Cameras

| Source | How it works | Tested |
|---|---|---|
| Phone, tablet, laptop or USB camera | The browser asks permission and sends frames to the API for analysis while the page is open | Permission denied: yes. Live detection, device switching, disconnect: with a simulated video stream. **Not with a physical camera.** |
| Photo | Upload, analysed on the server | Yes |
| Video | Upload in the background, sampled and tracked, with a timeline of findings | Yes |
| HTTP camera (MJPEG) | The API connects and reconnects on its own | With a local test stream only, including wrong password and lost connection |
| RTSP camera or NVR channel | Same gateway, through FFmpeg over TCP | **Not tested with any device.** |
| ONVIF discovery | Not implemented. Enter the RTSP address from the camera's manual | |

No camera model is claimed as supported until it has been tried. Please record devices that work here.

## Adding a network camera

1. Find the stream address, for example `rtsp://192.168.1.20:554/stream1`. Use the low-resolution sub-stream: 720p at 5–10 fps is enough.
2. Create a camera user with view rights only.
3. In **Cameras**, choose **Add camera**, enter address, user name and password, and press **Test connection**. It succeeds only if a picture was really decoded.
4. Draw restricted zones on the picture if needed, then start monitoring.

## Where the API must run

A server in the cloud cannot see cameras on a site's private network, and private addresses are refused by default so that
nobody can use the API to probe the network it runs in. Options:

- **Run the API on site** (a small PC) with `ALLOW_PRIVATE_CAMERA_HOSTS=true`, sharing the production database. Best for several cameras.
- **Connect the site by VPN** to a server that you control, with the same setting.
- **Publish the stream** through a relay that requires a password and encryption. Never forward a camera's port straight to the internet.

Expect about one CPU core for 5–8 cameras at one analysed frame per second (110 ms per frame on an Apple M1; slower on small cloud instances).

## What is protected

- Stream address, user name and password are encrypted in the database. The API never returns them, and shows only the host to people who manage cameras.
- Live pictures go through the API to signed-in project members. Contractors cannot open cameras.
- FFmpeg's own messages are silenced because they can contain passwords.
- Frames are kept only when they are evidence for a violation.

## States

`online` means a frame was decoded just now. Otherwise the page says `connecting`, `offline` with the reason and the time of the last picture, or `stopped`.
