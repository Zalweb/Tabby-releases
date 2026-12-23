# Tabby — Releases & Web Distribution

Official public distribution repository and web home for [Tabby](https://tabby-web-fawn.vercel.app/) — Shared expenses for Filipino barkadas. Keep tabs. Settle up.

## Downloads

- [Android APK (Latest)](https://github.com/Zalweb/Tabby-releases/releases/latest/download/Tabby.apk)
- [iPhone sideload IPA (1.1.0+90)](https://github.com/Zalweb/Tabby-releases/releases/download/v1.1.0%2B90/Tabby.ipa)
- [All Releases](https://github.com/Zalweb/Tabby-releases/releases)

## Website
The source files in this repository power the public Tabby landing page deployed to Vercel.

## SideStore on iPhone

After [setting up SideStore](https://docs.sidestore.io/docs/installation/prerequisites), connect to Wi-Fi and LocalDevVPN. Open Sources, tap + and paste the [Tabby source URL](https://raw.githubusercontent.com/Zalweb/Tabby-releases/main/sidestore.json).

```
https://raw.githubusercontent.com/Zalweb/Tabby-releases/main/sidestore.json
```

Add the source and install Tabby. Check My Apps for updates and refresh both SideStore and Tabby before their signing periods expire. Refreshing renews a signature. Tap Update to install a newer release.

The [feed workflow](https://github.com/Zalweb/Tabby-releases/actions/workflows/sidestore.yml) checks the latest public IPA on publication, twice daily and on manual runs. It checks the download URL, size, digest, bundle ID and version against the release, then reads the app permissions from the IPA. A failed check leaves the existing source intact.
