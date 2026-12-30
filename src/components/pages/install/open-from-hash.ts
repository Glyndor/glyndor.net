// A link to a channel (/install#apt) opens that row's details, also when the hash changes while the
// page is open. Without script the details stay closed and the row is still reached.
export function openFromHash(hash: string, root: Pick<Document, "getElementById">) {
	let id = "";
	try {
		id = decodeURIComponent(hash.slice(1));
	} catch {
		// A malformed escape names no row.
		return;
	}
	const details = id ? root.getElementById(id)?.querySelector("details") : null;
	if (details) details.open = true;
}

export function watchHash(
	view: {
		location: { hash: string };
		addEventListener: (type: "hashchange", listener: () => void) => void;
	},
	root: Pick<Document, "getElementById">,
) {
	const open = () => openFromHash(view.location.hash, root);
	view.addEventListener("hashchange", open);
	open();
}
