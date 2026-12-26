# Apex Moto Speedo

High-contrast motorcycle GPS speedometer Progressive Web App (PWA) engineered for glanceable road legibility, Kalman-filtered speed smoothing, GPS spike rejection, and signal dropout recovery.

**Live App:** [speedmetergps.vercel.app](https://speedmetergps.vercel.app)

> **Placement Note:** Copy this file into `N-AVTEJ/speed_meter_gps/README.md` (currently missing a README) and add an MIT `LICENSE` file to match the open-source license claim.

---

## Why This Exists

Raw browser `Geolocation` velocity readings suffer from multipath jitter, sudden coordinate jumps under overpasses, and silent stalls when GPS fixes drop. Apex Moto Speedo wraps the Geolocation stream in a deterministic signal-processing pipeline tailored for motorcycle dash readability.

---

## Signal Processing Pipeline

```
  Navigator.geolocation.watchPosition()
                  |
                  v
    [ Accuracy & Jump Rejection Gate ]   <-- discards low-accuracy / teleport spikes
                  |
                  v
    [ 1D Kalman Velocity Filter ]        <-- smooths jitter without sluggish lag
                  |
                  v
    [ Dropout Watchdog Timer ]           <-- detects stale fixes & flags signal loss
                  |
                  v
    [ High-Contrast Superbike TFT UI ]   <-- glanceable speed, trip, peak velocity
```

---

## Tech Stack

- **Runtime**: Vanilla JavaScript / Vite / Progressive Web App (installable offline-ready manifest)
- **Sensors**: HTML5 Geolocation API (`enableHighAccuracy: true`)
- **Deployment**: Vercel ([speedmetergps.vercel.app](https://speedmetergps.vercel.app))

---

## Local Setup

```bash
git clone https://github.com/N-AVTEJ/speed_meter_gps.git
cd speed_meter_gps
npm install
npm run dev
```

*Note: Modern browsers require HTTPS or `localhost` for `navigator.geolocation`.*

---

## License

MIT License — add a root `LICENSE` file in the repository to formalize open-source distribution.
