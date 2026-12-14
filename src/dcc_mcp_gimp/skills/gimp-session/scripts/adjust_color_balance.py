from dcc_mcp_core.skill import run_main

from dcc_mcp_gimp.skill_tools import bridge_main

main = bridge_main(
    "gimp.adjust_color_balance", "Adjust color balance across shadows, midtones, and highlights."
)

if __name__ == "__main__":
    run_main(main)
