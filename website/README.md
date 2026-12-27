# Statistics page

Builds one HTML file that shows when the login attempts come, from where, and what they try. It uses
only the Python standard library (3.11 or newer).

```
python website/build.py --demo    # made-up attempts, clearly marked on the page
python website/build.py           # the attempts collected by tools/collect.py
```

This publishes nothing. The result is saved in `data/website`, which Git ignores.

## Publish

The page is at <https://davidbgotten.github.io/azure-honeypot/>. To update it, run from the top folder:

```
python tools/collect.py
python website/publish.py
```

The second command builds the page, opens it, and asks before it publishes anything. It then replaces
the branch `gh-pages` with a single commit that contains only the finished page. The stored attempts
never leave the computer and the private storage. GitHub cannot build the page itself, because it has
no access to them.

The first time, GitHub must be told to use the branch: **Settings > Pages > Deploy from a branch**,
then `gh-pages` and `/ (root)`.

**Take the page down:** choose **Unpublish site** on the same settings page. An earlier version is
replaced on the site, but its commit can still exist on GitHub for a while, so look through the page
before answering yes.

## Files

| File | Contents |
|---|---|
| `build.py` | Reads the attempts and saves the page |
| `publish.py` | Puts the page on GitHub Pages, after asking |
| `stats.py` | Counts, and decides what may be shown |
| `page.py` | Turns the totals into HTML |
| `demo.py` | Makes up attempts |
| `assets/` | Page template, style, script, font and country names |

## Personal data

The page only contains totals. There are no IP addresses in the files it is built from, but attackers
can type anything as a user name or password, including someone's email address. A value is only listed
if:

- at least 3 different addresses tried it **on the same day**, so that it comes from a shared list and
  not from one person. Addresses are numbered per day, so the same number on two days says nothing.
- it does not contain an email address or an IP address. Attackers may try the address of the
  server itself, which should not be published either.

These rules are not perfect. A real name that many attackers try would be listed, so look through the
page before publishing it.

My own test logins are left out, see `OWN_TESTS` in `stats.py`.

## Text written by attackers

A password can be a piece of HTML. All values are escaped, so the browser shows them as text. As a
second barrier, the page's Content Security Policy only allows the page's own script, recognised by
its fingerprint, and does not load anything from other sites.

## Credits

- Countries: [IP Geolocation by DB-IP](https://db-ip.com),
  [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). The link on the page is required.
- Font: [Martian Mono](https://github.com/evilmartians/mono), SIL Open Font License, see
  `assets/OFL.txt`.
