from typing import List


def get_total_matches_for_a_season(total_teams: int):
    total_matches = (total_teams * (total_teams - 1)) / 2
    return total_matches


def get_total_rounds_for_a_season(total_teams: int):
    if total_teams % 2 != 0:
        return total_teams
    else:
        return total_teams - 1


def generate_rounds_and_matches(teams: List[str]) -> List:
    """
    Generate  rounds  and matches for a season with a total of "n" participating teams.
    Args:
        teams (list): List of participating team
    Returns:
        List: get list of round consist of list of team pair. Team pair indicates a match
    """
    total_team = len(teams)
    # Check total team number is odd. If Odd teams add a mock team to the list
    if total_team % 2 != 0:
        teams.append("mock")
        total_team += 1
    total_round = total_team - 1
    schedule = list()
    for round in range(total_round):
        matches = []
        for i in range(total_team // 2):
            match = (teams[i], teams[-i - 1])
            if "mock" not in match:
                matches.append(match)
        schedule.append(matches)
        # Rotate the teams for the next round
        teams.insert(1, teams.pop())
    return schedule
