#!/usr/bin/env bash
# Gemeinsame Funktionen für das Zusammenspiel mit Windows (Dual-Boot).
# Wird von dualboot und windows-einmalig eingebunden.
# shellcheck disable=SC1111,SC2034

ESP_TYPE="c12a7328-f81f-11d2-ba4b-00a0c93ec93b"   # GPT-Typ der EFI-Systempartition
WIN_EFI='EFI/Microsoft/Boot/bootmgfw.efi'
FENSTRA_EFI='EFI/fedora/shimx64.efi'
FENSTRA_LABEL="Fenstra"

# Alle EFI-Partitionen: „GERÄT UUID PARTUUID“ je Zeile
esp_liste() {
    lsblk -rno PATH,PARTTYPE,UUID,PARTUUID 2>/dev/null \
        | awk -v t="$ESP_TYPE" 'tolower($2) == t { print $1, $3, tolower($4) }'
}

# Liegt DATEI (z. B. EFI/Microsoft/Boot/bootmgfw.efi) auf der EFI-Partition GERÄT?
esp_hat_datei() {
    local dev=$1 uuid=$2 datei=$3
    if [[ -n "${FENSTRA_ESP_ROOT:-}" ]]; then          # Testbetrieb
        [[ -f "$FENSTRA_ESP_ROOT/$uuid/$datei" ]]
        return
    fi
    local ziel tmp rc=1
    ziel=$(findmnt -rno TARGET -S "$dev" 2>/dev/null | head -n1 || true)
    if [[ -n "$ziel" ]]; then
        [[ -f "$ziel/$datei" ]] && rc=0
    else
        tmp=$(mktemp -d)
        if mount -o ro "$dev" "$tmp" 2>/dev/null; then
            [[ -f "$tmp/$datei" ]] && rc=0
            umount "$tmp"
        fi
        rmdir "$tmp"
    fi
    return $rc
}

# UUID der EFI-Partition, auf der Windows liegt (leer, wenn kein Windows)
windows_esp_uuid() {
    local dev uuid
    while read -r dev uuid _; do
        if esp_hat_datei "$dev" "$uuid" "$WIN_EFI"; then
            echo "$uuid"
            return 0
        fi
    done < <(esp_liste)
    return 1
}

# Boot-Eintrag (Nummer, z. B. 0003), der auf DATEI zeigt und dessen Partition existiert.
# Aktive Einträge (*) werden bevorzugt.
efi_eintrag_fuer() {
    local datei=${1//\//\\}   # EFI-Pfade mit Backslash
    local vorhanden
    vorhanden=$(esp_liste | awk '{print $3}')
    # Übergabe über die Umgebung: awk -v würde die Backslashes im Pfad umdeuten
    efibootmgr -v 2>/dev/null | DATEI="$datei" VORHANDEN="$vorhanden" awk '
        BEGIN {
            datei = ENVIRON["DATEI"]
            n = split(ENVIRON["VORHANDEN"], v, "\n"); for (i = 1; i <= n; i++) ok[v[i]] = 1
        }
        /^Boot[0-9A-Fa-f][0-9A-Fa-f][0-9A-Fa-f][0-9A-Fa-f]/ {
            if (index(tolower($0), tolower(datei)) == 0) next
            id = substr($1, 5, 4); aktiv = ($1 ~ /\*$/)
            pu = ""
            if (match(tolower($0), /hd\([0-9]+,gpt,[0-9a-f-]+/)) {
                s = substr(tolower($0), RSTART, RLENGTH); sub(/.*,gpt,/, "", s); pu = s
            }
            if (pu != "" && !(pu in ok)) next
            if (aktiv && erster_aktiv == "") erster_aktiv = id
            if (erster == "") erster = id
        }
        END { if (erster_aktiv != "") print erster_aktiv; else if (erster != "") print erster }'
}

boot_reihenfolge() {
    efibootmgr 2>/dev/null | sed -n 's/^BootOrder: *//p'
}
