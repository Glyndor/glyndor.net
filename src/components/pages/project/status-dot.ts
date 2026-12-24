import type { StatusKey } from "@/lib/i18n/en";

export const dotClass = (status: StatusKey) =>
	status === "released"
		? "text-signal-green dot-pulse"
		: status === "comingSoon"
			? "text-accent"
			: "text-signal-amber";
