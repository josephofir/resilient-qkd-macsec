# Resilient QKD Integration with MACsec

Proof-of-concept for distributing quantum-derived keys into MACsec Key Agreement (MKA),
plus the measurement harness used to evaluate the overhead.

## Files

| File | What it does |
|---|---|
| `qkd_kme.py` | Emulated QKD Key Management Entity — serves SAKs over a socket API at a configurable key rate |
| `mka_protocol.py` | MKPDU structures and MKA session logic, with a custom `QKD_Key_Id` TLV (parameter set type 255) |
| `experiment_runner.py` | Measures MKPDU size, handshake latency, CPU and memory, baseline vs. QKD-enabled |
| `generate_figures.py` | Renders the topology diagram and results charts from the experiment JSON |

## Run

```bash
pip install psutil matplotlib numpy
python experiment_runner.py     # writes results JSON
python generate_figures.py      # writes figure*.png
```

## Notes

The KME is an emulator: keys come from `secrets`, not from real quantum hardware.
The interface is what's under test, not the key source.
