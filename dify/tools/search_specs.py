import tools.scout_client as scout


class SearchSpecsTool(scout.ScoutTool):
    tool_name = "search_specs"
    int_parameters = ('limit',)
