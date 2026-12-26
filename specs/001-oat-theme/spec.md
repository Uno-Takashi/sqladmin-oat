# Feature Specification: Oat theme for sqladmin

**Feature Branch**: `001-oat-theme`

**Created**: 2026-12-26

**Status**: Accepted

**Input**: A theme for sqladmin in the design of Oat UI, with light and dark mode. It is the first of three designs, so
the way it is packaged and switched on has to fit the other two.

## User Scenarios & Testing

### User Story 1 - Switching the theme on (P1)

A developer installs the package and changes one line where the `Admin` is made. Every page has the new look.

**Acceptance Scenarios**:

1. **Given** an application with an `Admin`, **When** the theme is installed on it, **Then** login, index, list,
   details, create, edit, custom views and error pages have the new look and keep working.
2. **Given** an own subclass of `Admin`, an authentication or authorization backend, a `base_url`, languages, or
   several admins, **When** the theme is installed, **Then** all of them work as before, and each admin can have its
   own options or no theme.
3. **Given** a project that overrides templates or static files of sqladmin, **When** the theme is installed, **Then**
   the files of the project still win.

### User Story 2 - Every page and field in light and dark mode (P1)

An editor uses the admin in the colour scheme of the system or in one of their choice, on a computer or a phone.

**Acceptance Scenarios**:

1. **Given** a dark system, **When** a page loads, **Then** it is dark from the first paint. A choice in the header
   wins over the system and is remembered.
2. **Given** any form field, dialog, filter, action or editor of sqladmin, **When** it is used in Chromium, Firefox or
   WebKit, **Then** it works and can be read in both modes.
3. **Given** a narrow screen, **When** a page loads, **Then** the menu opens from a button, and only tables scroll
   sideways.

### User Story 3 - Own colours (P2)

A developer picks an accent colour, a grey, a corner radius or single tokens in Python.

**Acceptance Scenarios**:

1. **Given** a colour name, **When** a page loads, **Then** buttons and links have it, readable in both modes.
2. **Given** a value that is not known or not safe in a stylesheet, **When** the theme is made, **Then** it fails with
   a message that names the option.

## Requirements

- **FR-001**: The theme is switched on in Python with one statement, and works on an existing `Admin` object.
- **FR-002**: Files are found in this order: project, theme, sqladmin.
- **FR-003**: `sqladmin_original/<template>` leads to the theme's version of a template, so the documented way to
  extend a template of sqladmin keeps working.
- **FR-004**: Pages of an admin load the files of that admin, also when an application has several.
- **FR-005**: Texts that the theme adds are translated into the languages of sqladmin.
- **FR-006**: The compatibility styles read only `--tblr-*` tokens.

## Success Criteria

- **SC-001**: Switching on needs no more than two changed lines.
- **SC-002**: axe reports no rule in the theme that it does not report in sqladmin's own look.
- **SC-003**: Every class name in sqladmin's templates and Python code has a style or is known to need none.
- **SC-004**: The wheel works in an empty project without Node.js.

## Out of Scope

- New features for sqladmin, such as a dashboard or other form fields.
- Correcting sqladmin's links when one application has several admins.
