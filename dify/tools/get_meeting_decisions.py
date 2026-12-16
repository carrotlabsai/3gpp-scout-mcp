import tools.scout_client as scout


class GetMeetingDecisionsTool(scout.ScoutTool):
    tool_name = "get_meeting_decisions"
    int_parameters = ('limit',)
