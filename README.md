# author_list_notion

Generate author lists, affiliations, acknowledgements and email addresses for CHEOPS Science Team publications using Notion, a CSV file or both.

Created by Adrien Leleu and modified by Chris Broeg. ORCID update by Luisa Serrano.

## Major changes in 3.0

Version 3.0 is a code refactor with no intended functional changes to author selection or output formatting. You can use the same command, YAML configuration and CSV files as in 2.1.

The script now has a `main()` entry point and separate functions for loading data, validating records, selecting and ordering authors, and formatting the output. Importing the module is safe for testing. The script prepares all six documents before writing any files.

### Bug fixes carried forward from 2.1

* **Author selection.** Configured names must match `Ref name` exactly. The CSV reader accepts both commas and semicolons between group IDs, so authors with multiple roles are included correctly.
* **Notion data.** The reader joins text split across formatting spans and selects the query API for the installed `notion-client` version.
* **Names and affiliations.** Hyphenated given names retain every initial. Blank addresses produce a valid zero marker, and numeric affiliation mode uses numbers directly.
* **Acknowledgements.** The merge combines matching single-author credits once, preserves the supplied initials and keeps explicitly shared credits intact. It accepts both `acknowledge` and `acknowledges`, handles optional final periods and skips empty entries.
* **Character warnings.** Warnings identify the author, field, line, column and Unicode character, with a snippet marking its location. Polish and Czech letters are accepted.

### Compatibility checks

We ran versions 2.1 and 3.0 with the same Notion snapshot and CSV across all 72 combinations of the documented output settings. All six files matched byte for byte in every run, for a total of 432 comparisons.

## Major changes in 2.0

* Added direct access to the CHEOPS Science Team database in Notion and support for combining Notion records with a local CSV.
* Moved all settings and author lists into `author_list_config.yaml`.
* Renamed the script to `author_list_notion.py` and added the `notion_client` and `yaml` dependencies.

## Inputs

In the `filenames` section of `author_list_config.yaml`, set `Source_of_author_data` to `Notion`, `CSV` or `Notion and CSV`.

* For Notion, you need an internet connection and the `notion-server-details.yaml` file from the CHEOPS Science Team Plone site.
* For CSV, set `filename_CSV` to the input filename. The supplied configuration uses `additional_authors.csv`.
* When using both sources, a CSV record replaces the entire Notion record with the same `Ref name`, including group IDs and membership dates.

### CSV columns

Use the exact column headings in `additional_authors.csv`.

* `Ref name` identifies the author in the YAML configuration.
* `ID` contains group IDs separated by commas or semicolons.
* `ORCID` holds the optional identifier linked to the author when `flag_orcid` is enabled.
* `Surname` and `First Name` give the name to print, including any additional initials.
* `Address` contains affiliations separated by semicolons.
* `Acknow` contains acknowledgements separated by semicolons.
* `EMAIL` supplies the author's email address.
* `Joined` and `Departed` define the membership dates required for automatic inclusion.

### Author selection

Set `paper_date` to the date of the paper. In the `authors` section, use each author's exact `Ref name`.

* `lead_author` names the first author.
* `major_contributors_list` lists additional key contributors to the paper (typically up to 4).
* `science_enablers_list` lists the 4 selected science enablers.
* `significant_contributors_list` lists significant contributors (up to 15%) before the alphabetical section.
* `MA_nominees` lists the 5 people selected by the mission architects.
* `selected_list` adds further authors to the alphabetical section.

Use `[]` for an empty list, for example `MA_nominees: []`.

The lead author and the three contributor groups appear first, in the order above. The script then sorts nominees, selected authors and automatically included members by surname. Automatic inclusion applies to `CST`, `Associate`, `Board`, `EO`, `MA`, `ESAPS` and `SE` when `Joined < paper_date < Departed`.

### Output settings

Set these options under `flags` in the YAML configuration.

* `flag_initials` selects initials (`true`) or full given names (`false`).
* `flag_orcid` adds ORCID links when enabled and an identifier is available.
* `affil` specifies the LaTeX affiliation command, for example `'\inst'`, `'\affil'` or `'$^'`.
* `author_separator` separates authors. Tested values are `', '`, `'\and'` and `'\and '`.
* `flag_inst_label` selects LaTeX labels and references (`true`) or explicit institute numbers (`false`).

## Output

Run the script from the directory containing `author_list_config.yaml`.

```sh
python author_list_notion.py
```

The script writes six files to the working directory.

* `authors.txt` contains the LaTeX author list with affiliation markers.
* `authors_lin.txt` lists author names without affiliations.
* `institutes.txt` contains the matching LaTeX institute list.
* `acknowledgements.txt` lists distinct acknowledgements in author order. Similar statements may need manual editing.
* `acknowledgements_magic_merge.txt` combines matching single-author acknowledgements.
* `emails.txt` lists available email addresses in author order.

## Updating the database 

The notion DB is kept up to date. If you have a request for modification please contact the ST chair or the mission manager.
