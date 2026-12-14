from dcc_mcp_core.skill import run_main

from dcc_mcp_gimp.skill_tools import bridge_main

main = bridge_main(
    "gimp.select_by_color", "Select pixels matching a color within a threshold."
)

if __name__ == "__main__":
    run_main(main)
