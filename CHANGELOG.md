# Changelog

The format follows [Keep a Changelog](https://keepachangelog.com/), the versions follow
[Semantic Versioning](https://semver.org/). Only a major version changes what the
[public interface](https://github.com/Uno-Takashi/sqladmin-oat/blob/main/specs/001-oat-theme/contracts/public-api.md) promises.

## Unreleased

- The icon `users`, also `fa-users`, has the new drawing of Lucide 1.98: two whole persons

## 1.1.0 (2026-12-27)

- The links and buttons on the page of a record can be clicked. A closed dialog was above them, so only the keyboard worked
- Light and Dark work in a browser that refuses to store the choice
- A page to which one goes back has the colour scheme and the menu that were chosen since. The buttons for the colour scheme also
  follow a choice in another window
- The menu only remembers the categories that somebody opened, not the one of the open page
- On a phone, the menu takes the focus when it opens, and it closes by a click on a link or beside
  it, and when the Tab key goes on to the page. A screen reader no longer reads the page behind it
- A page on paper is as wide as the paper: the empty column of the menu had squeezed it. Icons are printed, and a dark page is
  printed in the light colours, also the text in TinyMCE
- With the contrast themes of Windows, icons, checkboxes, switches, the current entry and the arrows of the menu, the number
  of the page, what is chosen in a list or a calendar, and the focus of a field can be seen
- An own subclass of `Admin` that puts its loader for templates around that of sqladmin has the theme too. An admin without the
  templates of sqladmin is a `ThemeError`
- The page to edit a record is no longer called "New ..." when a project has a copy of `edit.html`, and an own page of a
  `ModelView` keeps its title
- In windows of 320 to about 1100 pixels, nothing above or below a list sticks out of its card
- "prev" and "next" look disabled when there is no such page, and a screen reader says so
- The menus and dialogs of TinyMCE and the dialogs of the JSON editor have the colours of the theme, so they are dark in dark
  mode. The page behind a dialog of TinyMCE is darker, no longer white
- The entries in the menus of the JSON editor are in one line and have no box in another colour
- The dialogs of Summernote look like the others: the main button is filled, the sign to close them is small, and there is no
  second frame
- The buttons with an arrow in the toolbar of CKEditor are no longer squeezed in a narrower window
- The focus on the button that closes a dialog or a message can be seen
- The focus in the search field and in the path of the JSON editor can be seen
- The arrows in the toolbar of CKEditor are no longer above the top bar when a form is scrolled
- With a light accent such as `lime` or `amber`, the text of a button under the pointer can be read, as with every accent
- With a colour such as `yellow` as the base, quiet text can be read
- A `badge` with a name of Tabler, such as `bg-success` or `bg-green`, can also be read with `text-white`, `text-light` or
  `text-dark`, and `text-white` on a background of your own is white in the dark scheme too
- In own pages, the text of `badge bg-success`, `badge bg-danger` and `badge bg-blue` can be read, that of `badge text-bg-primary`
  with every accent, and a `table` is inside of a narrow card
- A text in the block `sidebar_footer` has the size and the edge of the menu, and a title that is too long ends with dots
- The buttons below a form are as wide as their texts. In long languages one covered another, or was wider than a phone
- A wrong number in a colour, a word that is no colour, `None` and other wrong types in `tokens` raise a `ThemeError`
- An error about an option says which one it is, such as `tokens['light']['card']: 'blu' is not a CSS colour.`
- Python 3.15 is supported

## 1.0.0 (2026-12-26)

The first version.

- Theme for all pages of sqladmin 0.34, on Oat UI 1.1.1, light and dark
- `OatTheme(...).install(admin)` for one or several admins. Templates and static files of the project still win
- Options for the accent and base colours, the corner radius, single tokens and a fixed colour scheme
- All fields, filters, dialogs and editors, and the languages of sqladmin
- Lucide icons, also for the menu of an application
- Python 3.10 to 3.14
- Chrome, Firefox and Safari
