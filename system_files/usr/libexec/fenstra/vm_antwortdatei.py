#!/usr/bin/env python3
"""Erzeugt die Antwortdatei (autounattend.xml) für eine unbeaufsichtigte Windows-11-Installation
in der Fenstra-Windows-VM.

Ergebnis: deutsches Windows 11 Pro mit lokalem Konto (kein Microsoft-Konto), Remotedesktop
und RemoteApp eingeschaltet, Energiesparen aus. Der eingetragene Schlüssel ist Microsofts
allgemeiner Installationsschlüssel für Windows Pro – er wählt nur die Edition aus und
aktiviert Windows NICHT. Zum Aktivieren wird eine eigene Lizenz benötigt.

  vm_antwortdatei.py ZIELDATEI      (Benutzer und Kennwort zeilenweise über die Standardeingabe)
"""
from __future__ import annotations

import sys
from pathlib import Path
from xml.sax.saxutils import escape

INSTALL_KEY_PRO = "VK7JG-NPHTM-C97JM-9MPGT-3V66T"   # allgemeiner Installationsschlüssel (keine Aktivierung)

ERSTANMELDUNG = [
    # Remotedesktop einschalten und in der Firewall freigeben (Gruppe sprachunabhängig per Ressourcen-ID)
    r'reg add "HKLM\System\CurrentControlSet\Control\Terminal Server" /v fDenyTSConnections /t REG_DWORD /d 0 /f',
    r'powershell -NoProfile -Command "Enable-NetFirewallRule -Group \"@FirewallAPI.dll,-28752\""',
    # RemoteApp: einzelne Programme als eigene Fenster unter Fenstra
    r'reg add "HKLM\SOFTWARE\Microsoft\Windows NT\CurrentVersion\Terminal Server\TSAppAllowList" /v fDisabledAllowList /t REG_DWORD /d 1 /f',
    r'reg add "HKLM\SOFTWARE\Policies\Microsoft\Windows NT\Terminal Services" /v fSingleSessionPerUser /t REG_DWORD /d 1 /f',
    # VM soll nicht einschlafen, sonst ist Remotedesktop weg
    r'powercfg /change standby-timeout-ac 0',
    r'powercfg /change hibernate-timeout-ac 0',
]

UMGEHUNG = [   # falls die virtuelle Hardware einmal nicht als Windows-11-tauglich erkannt wird
    r'reg add HKLM\SYSTEM\Setup\LabConfig /v BypassTPMCheck /t REG_DWORD /d 1 /f',
    r'reg add HKLM\SYSTEM\Setup\LabConfig /v BypassSecureBootCheck /t REG_DWORD /d 1 /f',
    r'reg add HKLM\SYSTEM\Setup\LabConfig /v BypassRAMCheck /t REG_DWORD /d 1 /f',
]

INTERNATIONAL = """
      <component name="{name}" processorArchitecture="amd64" publicKeyToken="31bf3856ad364e35" language="neutral" versionScope="nonSxS" xmlns:wcm="http://schemas.microsoft.com/WMIConfig/2002/State">
{setup_ui}        <InputLocale>0407:00000407</InputLocale>
        <SystemLocale>de-DE</SystemLocale>
        <UILanguage>de-DE</UILanguage>
        <UserLocale>de-DE</UserLocale>
      </component>"""


def befehle(liste: list[str], element: str, tag: str) -> str:
    teile = []
    for i, cmd in enumerate(liste, start=1):
        teile.append(f"""          <{element} wcm:action="add">
            <Order>{i}</Order>
            <{tag}>{escape(cmd)}</{tag}>
          </{element}>""")
    return "\n".join(teile)


def antwortdatei(benutzer: str, kennwort: str, computername: str = "FENSTRA-VM") -> str:
    b, k = escape(benutzer), escape(kennwort)
    return f"""<?xml version="1.0" encoding="utf-8"?>
<!-- Erzeugt von Fenstra (fenstra-vm-einrichten). Unbeaufsichtigte Installation für die Windows-VM. -->
<unattend xmlns="urn:schemas-microsoft-com:unattend" xmlns:wcm="http://schemas.microsoft.com/WMIConfig/2002/State">
  <settings pass="windowsPE">{INTERNATIONAL.format(name="Microsoft-Windows-International-Core-WinPE", setup_ui='''        <SetupUILanguage><UILanguage>de-DE</UILanguage></SetupUILanguage>
''')}
      <component name="Microsoft-Windows-Setup" processorArchitecture="amd64" publicKeyToken="31bf3856ad364e35" language="neutral" versionScope="nonSxS">
        <RunSynchronous>
{befehle(UMGEHUNG, "RunSynchronousCommand", "Path")}
        </RunSynchronous>
        <DiskConfiguration>
          <Disk wcm:action="add">
            <DiskID>0</DiskID>
            <WillWipeDisk>true</WillWipeDisk>
            <CreatePartitions>
              <CreatePartition wcm:action="add"><Order>1</Order><Type>EFI</Type><Size>300</Size></CreatePartition>
              <CreatePartition wcm:action="add"><Order>2</Order><Type>MSR</Type><Size>16</Size></CreatePartition>
              <CreatePartition wcm:action="add"><Order>3</Order><Type>Primary</Type><Extend>true</Extend></CreatePartition>
            </CreatePartitions>
            <ModifyPartitions>
              <ModifyPartition wcm:action="add"><Order>1</Order><PartitionID>1</PartitionID><Format>FAT32</Format><Label>System</Label></ModifyPartition>
              <ModifyPartition wcm:action="add"><Order>2</Order><PartitionID>3</PartitionID><Format>NTFS</Format><Label>Windows</Label><Letter>C</Letter></ModifyPartition>
            </ModifyPartitions>
          </Disk>
        </DiskConfiguration>
        <ImageInstall>
          <OSImage>
            <InstallTo><DiskID>0</DiskID><PartitionID>3</PartitionID></InstallTo>
          </OSImage>
        </ImageInstall>
        <UserData>
          <ProductKey><Key>{INSTALL_KEY_PRO}</Key><WillShowUI>OnError</WillShowUI></ProductKey>
          <AcceptEula>true</AcceptEula>
        </UserData>
      </component>
  </settings>
  <settings pass="specialize">
      <component name="Microsoft-Windows-Shell-Setup" processorArchitecture="amd64" publicKeyToken="31bf3856ad364e35" language="neutral" versionScope="nonSxS">
        <ComputerName>{escape(computername)}</ComputerName>
        <TimeZone>W. Europe Standard Time</TimeZone>
      </component>
  </settings>
  <settings pass="oobeSystem">{INTERNATIONAL.format(name="Microsoft-Windows-International-Core", setup_ui="")}
      <component name="Microsoft-Windows-Shell-Setup" processorArchitecture="amd64" publicKeyToken="31bf3856ad364e35" language="neutral" versionScope="nonSxS">
        <OOBE>
          <HideEULAPage>true</HideEULAPage>
          <HideOEMRegistrationScreen>true</HideOEMRegistrationScreen>
          <HideOnlineAccountScreens>true</HideOnlineAccountScreens>
          <HideWirelessSetupInOOBE>true</HideWirelessSetupInOOBE>
          <HideLocalAccountScreen>true</HideLocalAccountScreen>
          <ProtectYourPC>3</ProtectYourPC>
        </OOBE>
        <UserAccounts>
          <LocalAccounts>
            <LocalAccount wcm:action="add">
              <Name>{b}</Name>
              <Group>Administrators</Group>
              <Password><Value>{k}</Value><PlainText>true</PlainText></Password>
            </LocalAccount>
          </LocalAccounts>
        </UserAccounts>
        <AutoLogon>
          <Username>{b}</Username>
          <Password><Value>{k}</Value><PlainText>true</PlainText></Password>
          <Enabled>true</Enabled>
          <LogonCount>1</LogonCount>
        </AutoLogon>
        <FirstLogonCommands>
{befehle(ERSTANMELDUNG, "SynchronousCommand", "CommandLine")}
        </FirstLogonCommands>
      </component>
  </settings>
</unattend>
"""


def main(argv: list[str]) -> int:
    if len(argv) != 1:
        print("Aufruf: vm_antwortdatei.py ZIELDATEI  (Benutzer/Kennwort über stdin)", file=sys.stderr)
        return 2
    zeilen = sys.stdin.read().split("\n")
    benutzer, kennwort = (zeilen + ["", ""])[:2]
    if not benutzer or not kennwort:
        print("Benutzer und Kennwort erforderlich", file=sys.stderr)
        return 2
    ziel = Path(argv[0])
    ziel.parent.mkdir(parents=True, exist_ok=True)
    ziel.write_text(antwortdatei(benutzer, kennwort), encoding="utf-8")
    ziel.chmod(0o600)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
