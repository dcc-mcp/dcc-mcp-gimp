from dcc_mcp_core.skill import run_main

from dcc_mcp_gimp.skill_tools import bridge_main

main = bridge_main(
    "gimp.invert_selection", "Invert the current selection of one image."
)

if __name__ == "__main__":
    run_main(main)
