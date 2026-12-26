# Tasks: Oat theme for sqladmin

**Input**: spec.md, plan.md, contracts/public-api.md

Each phase is one or two pull requests.

## Phase 1: Setup

- [x] T001 Package metadata, Dev Container, CI, asset build in frontend/

## Phase 2: An application to look at

- [x] T002 Example with every page, field, filter, action and editor in example/
- [x] T003 Screenshots of all states, also of sqladmin's own look, in scripts/screenshot.py

## Phase 3: User Story 1 - Switching the theme on (P1)

- [x] T004 [US1] `OatTheme.install` in theme.py and installation.py
- [x] T005 [US1] Tests for overrides, backends, base_url, languages and several admins in tests/integration/

## Phase 4: User Story 2 - Every page and field (P1)

- [x] T006 [US2] Shell, menu, login and error page in templates/ and theme.css
- [x] T007 [US2] Texts of the theme in translations/
- [x] T008 [US2] Class names of Tabler in tabler-compat.css and sqladmin-compat.css
- [x] T009 [US2] Select2, flatpickr and the editors in widgets-compat.css and sqladmin-widgets.css
- [x] T010 [US2] Browser tests with axe in tests/e2e/

## Phase 5: User Story 3 - Own colours (P2)

- [x] T011 [US3] `accent`, `base`, `radius`, `tokens` and `color_scheme` in domain/theme.py

## Phase 6: Release

- [x] T012 README, docs/ and pictures
- [x] T013 Package check in scripts/check_package.py
- [x] T014 Release workflow and project skills
