import tools.scout_client as scout


class CompanyPositionsTool(scout.ScoutTool):
    tool_name = "company_positions"
    int_parameters = ('limit',)
    list_parameters = ('companies', 'stance')
