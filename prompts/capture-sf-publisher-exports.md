# Capture current San Francisco publisher exports

Use this prompt for a browser-capable agent with access to the checkout and its local Downloads folder. The goal is to save official exports for local replay and publish only structural identifiers, counts, and source links.

> Work from the official [San Francisco code library](https://codelibrary.amlegal.com/codes/san_francisco/latest/overview). Open the live overview and record the visible edition and the date. Run `python3 tools/capture_exports.py sources` to get the official collection links. Compare the live edition to the pinned edition before using the checked-in importer. If they differ, preserve both, stop before mixing them, and explain what needs to be updated.
>
> Use the publisher's visible **Download** control. Start with one smaller full collection such as Port, Park, or Municipal Elections. Select just that full collection, choose HTML, and wait for the export entry to finish. In the export panel, use the completed entry's **OPEN** link and verify that an HTML file actually arrived. Closing the settings dialog or seeing a progress spinner is not a download receipt. Wait for completion before submitting another request, or keep at most two small requests open if the interface supports it.
>
> If a full collection times out, stop that request and try a smaller, named chapter through the normal chapter control. Record the chapter's canonical link and use `bounded_chapter` when adopting it. Never report a partial export or an untried root as a complete collection. If ordinary controls show denial, sign-in restrictions, or a failed direct download, record the exact scope and result. Don't retry the denied URL, use hidden endpoints or session identifiers, vary identities, or route around access controls. Don't contact or pay anyone.
>
> Keep each downloaded file intact. Run `python3 tools/current_export.py inspect /path/to/download.html` to verify its publisher stylesheet, closing HTML and paired section destinations. Record the expected marker count and the actual collection selection you observed. Use `python3 tools/capture_exports.py adopt` to copy the exact bytes into the ignored local capture area and create the hash/source/scope/date receipt. Never paste code bodies into chat or snapshots. Never commit raw exports, full text, captured display assets, cookies, download URLs, credentials, or the ignored capture area.
>
> Replay and validate the source locally. Refresh only the structural projection and its generated Lean facts; keep any missing collections visible and any date or scope uncertainty explicit. Check the diff and Git status before any commit. If the owner hasn't authorized publishing, stop with the verified local changes and counts.

For the process behind these steps, see the [publisher's chapter and section instructions](https://wayneco.us/ALPCodeLibrary_HELP.pdf#page=5) and [supported download formats](https://wayneco.us/ALPCodeLibrary_HELP.pdf#page=12).
