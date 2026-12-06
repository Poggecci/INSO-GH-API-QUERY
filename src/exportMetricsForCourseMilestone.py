import csv
import json
import logging
from datetime import datetime

from dotenv import load_dotenv
from src.utils.constants import pr_tz
from src.generateTeamMetrics import getTeamMetricsForMilestone
from src.getTeamMembers import getTeamMembers

from src.utils.models import MilestoneData
from src.utils.parseDateTime import get_milestone_start, get_milestone_end


def writeMilestoneToCsv(milestone_data: MilestoneData, csv_file_path: str):
    with open(csv_file_path, mode="w", newline="") as csv_file:
        writer = csv.writer(csv_file)
        writer.writerow(
            [
                "Developer",
                "Points Closed",
                "Percent Contribution",
                "Individual Grade",
                "Milestone Grade",
            ]
        )
        writer.writerow(
            ["Total", milestone_data.totalPointsClosed, "/100%", "/100%", "/100%"]
        )
        for developer, metrics in milestone_data.devMetrics.items():
            writer.writerow(
                [
                    developer,
                    round(metrics.pointsClosed, 1),
                    round(metrics.percentContribution, 1),
                    round(metrics.individualGrade, 1),
                    round(metrics.milestoneGrade, 1),
                ]
            )


if __name__ == "__main__":
    import sys
    import os

    if len(sys.argv) < 2:
        exit(0)
    _, course_config_file, *_ = sys.argv
    load_dotenv()
    # idk why this isn't working, so hardcode for now. Kinda had to anyway cuz managers are hard coded rn
    # teams = get_teams(org)
    with open(course_config_file) as course_config:
        config_dict = json.load(course_config)

    if config_dict.get("version", "1.0").startswith("1."):
        organization = config_dict["organization"]
        metricsDirectory = config_dict["metricsDirectory"]
        teams_and_teamdata = config_dict["teams"]
        if (
            config_dict.get("milestoneStartsOn", None) is None
            or not config_dict["milestoneStartsOn"]
            or config_dict["milestoneStartsOn"] is None
            or config_dict.get("milestoneEndsOn", None) is None
            or config_dict["milestoneEndsOn"] is None
            or not config_dict["milestoneEndsOn"]
        ):
            startDate = datetime.now(tz=pr_tz)
            endDate = datetime.now(tz=pr_tz)
            useDecay = False
        else:
            startDate = get_milestone_start(config_dict["milestoneStartsOn"])
            endDate = get_milestone_end(config_dict["milestoneEndsOn"])
            useDecay = True

        print("Organization: ", organization)

        team_metrics = {}
        for team, teamdata in teams_and_teamdata.items():
            print("Team: ", team)
            print("Managers: ", teamdata["managers"])
            milestone = teamdata["milestone"]
            print("Milestone: ", milestone)
            members = getTeamMembers(organization, team)
            loggingLevels = [logging.ERROR, logging.INFO, logging.DEBUG]
            configVerbosity = int(teamdata.get("verbosity", 1))
            if configVerbosity < 0 or configVerbosity >= len(loggingLevels):
                print(
                    f"Verbosity value must be within [0, {len(loggingLevels)}). Default value 1 will be used."
                )
                configVerbosity = 1
            verbosity = loggingLevels[configVerbosity]
            logger = logging.getLogger(milestone)
            logger.setLevel(verbosity)
            logFileName = f"{milestone}-{team}-{organization}.log"
            logFileHandler = logging.FileHandler(logFileName)
            formatter = logging.Formatter("%(levelname)s: %(message)s")
            logFileHandler.setFormatter(formatter)
            logger.addHandler(logFileHandler)

            team_metrics[team] = getTeamMetricsForMilestone(
                org=organization,
                team=team,
                milestone=teamdata["milestone"],
                milestoneGrade=teamdata["milestoneGrade"],
                members=members,
                managers=[manager["name"] for manager in teamdata["managers"]],
                startDate=startDate,
                endDate=endDate,
                useDecay=useDecay,
                sprints=config_dict.get("sprints", 2),
                minTasksPerSprint=config_dict.get("minTasksPerSprint", 1),
                shouldCountOpenIssues=config_dict.get("countOpenIssues", False),
                issuePreProcessingHooks=teamdata.get("issuePreProcessingHooks", []),
                rejectedIssues=teamdata.get("rejectedIssues", []),
                logger=logger,
            )
            os.makedirs(metricsDirectory, exist_ok=True)
            writeMilestoneToCsv(
                team_metrics[team],
                f"{metricsDirectory}/{teamdata['milestone']}-{team}-{organization}.csv",
            )
