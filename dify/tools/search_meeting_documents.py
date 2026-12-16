import tools.scout_client as scout


class SearchMeetingDocumentsTool(scout.ScoutTool):
    tool_name = "search_meeting_documents"
    int_parameters = ('limit', 'offset')
    bool_parameters = ('all_mentions',)
