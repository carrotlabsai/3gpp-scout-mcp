import tools.scout_client as scout


class ReadClauseTool(scout.ScoutTool):
    tool_name = "read_clause"
    int_parameters = ('window_words', 'occurrence')
    bool_parameters = ('list_subclauses',)
