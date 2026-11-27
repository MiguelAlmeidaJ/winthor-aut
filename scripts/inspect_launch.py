import psutil


def main():
    print("=== APP CONTROLLER LAUNCH INFO ===")

    for process in psutil.process_iter(
        ["pid", "name", "exe"]
    ):
        try:
            name = process.info["name"] or ""

            if name.lower() != "appcontroller.exe":
                continue

            print(f"\nPID: {process.pid}")
            print(f"Executável: {process.exe()}")
            print(f"Diretório: {process.cwd()}")

            print("\nArgumentos de inicialização:")

            for index, arg in enumerate(process.cmdline()):
                print(f"[{index}] {arg}")

            parent = process.parent()

            if parent:
                print("\nProcesso pai:")
                print(f"PID: {parent.pid}")
                print(f"Nome: {parent.name()}")

        except (
            psutil.NoSuchProcess,
            psutil.AccessDenied,
        ) as error:
            print(f"Erro: {error}")


if __name__ == "__main__":
    main()