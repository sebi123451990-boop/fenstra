# Lokale Befehle zum Bauen (benötigt podman und just)
image := "localhost/fenstra"
tag := "latest"

# Image bauen (AMD/Intel-Grafik)
build:
    podman build -t {{image}}:{{tag}} .

# Image für NVIDIA-Grafikkarten bauen
build-nvidia:
    podman build --build-arg BASE_IMAGE=ghcr.io/ublue-os/bazzite-nvidia:stable -t {{image}}-nvidia:{{tag}} .

# Installations-ISO: wird auf GitHub gebaut (Workflow „Image bauen“, Job „iso“, Titanoboa).
# Das „anaconda-iso“ von bootc-image-builder ist hier absichtlich NICHT verwendet:
# es installiert ohne Rückfrage auf die erste Festplatte und würde Windows löschen.
iso:
    @echo "Das ISO wird auf GitHub gebaut: Actions → „Image bauen“ → Run workflow. Siehe README." && exit 1

# Tests für den Programm-Starter ausführen
test:
    python3 -m unittest discover -s tests -v
