# Fenstra – kostenfreie Windows-Alternative
# Basis: Bazzite (Fedora Atomic, KDE Plasma, Steam/Proton, Treiber, HDR)
# Für NVIDIA-Grafikkarten: --build-arg BASE_IMAGE=ghcr.io/ublue-os/bazzite-nvidia:stable

ARG BASE_IMAGE=ghcr.io/ublue-os/bazzite:stable

FROM scratch AS ctx
COPY build_files /

FROM ${BASE_IMAGE}

# Adresse des fertigen Images (z. B. ghcr.io/meinname/fenstra) – für die Signaturprüfung bei Updates
ARG IMAGE_REPO=""

LABEL org.opencontainers.image.title="Fenstra" \
      org.opencontainers.image.description="Linux-Desktop, der Linux- und Windows-Programme gleichermaßen ausführt" \
      org.opencontainers.image.licenses="Apache-2.0"

# Eigene Systemdateien (Starter, Rezepte, Dienste, Desktop-Integration)
COPY system_files /

RUN --mount=type=bind,from=ctx,source=/,target=/ctx \
    --mount=type=cache,dst=/var/cache \
    --mount=type=cache,dst=/var/log \
    --mount=type=tmpfs,dst=/tmp \
    IMAGE_REPO="${IMAGE_REPO}" bash /ctx/build.sh && \
    ostree container commit

RUN bootc container lint
