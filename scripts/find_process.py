
import psutil

KEYWORDS = (
    "winthor",
    "controller",
    "totvs",
    "goglobal",
    "go-global",
    "graphon",
    "gg-client",
    "ggclient",
    "pcclient",
)


def main():
    print("=== BUSCANDO PROCESSOS ===\n")

    found = 0

    for process in psutil.process_iter(
        ["pid", "name", "exe"]
    ):
        try:
            info = process.info

            name = info["name"] or ""
            exe = info["exe"] or ""

            if any(
                keyword in f"{name} {exe}".lower()
                for keyword in KEYWORDS
            ):
                found += 1

                print(f"PID: {info['pid']}")
                print(f"Nome: {name}")
                print(f"Executável: {exe}")
                print("-" * 60)

        except (
            psutil.NoSuchProcess,
            psutil.AccessDenied,
        ):
            continue

    print(f"\nProcessos encontrados: {found}")


if __name__ == "__main__":
    main()
