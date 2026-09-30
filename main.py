import csv
import os
import json
from pathlib import Path

def check_top_3_umas(json_data: list[dict]):
    out_rows = []
    for race_data in json_data:
        temp = dict()
        for uma in race_data["playerTeamMemberArray"]:
            temp[uma["charaName"]] = uma["finishOrder"] + 1
        out_rows.append(temp)

    out_filename = "output.csv"

    with open(out_filename, "w", encoding="utf-8", newline="") as file:
        writer = csv.DictWriter(file, delimiter="\t", fieldnames=[k for k, v in out_rows[0].items()])
        writer.writeheader()
        writer.writerows(out_rows)

def get_all_umas(json_data: list[dict]):
    out_rows = []
    keys: set[str] = set()
    for race_data in json_data:
        temp = dict()
        for uma in race_data["raceHorse"]:
            if uma["trainedCharaData"] is None: continue
            if uma["responseHorseData"]["owner_trainer_name"] != "":
                trainer_name = uma["responseHorseData"]["owner_trainer_name"].strip()
            else:
                trainer_name = uma["responseHorseData"]["trainer_name"].strip()
            style_arr = ["", "Front", "Pace", "Late", "End"]
            uma_table_name = f"{uma['charaName']} ({trainer_name}) - {style_arr[uma['responseHorseData']['running_style']]}, {uma['trainedCharaData']['rankScore']}"
            keys.add(uma_table_name)
            temp[uma_table_name] = uma["finishOrder"] + 1
        out_rows.append(temp)

    out_filename = "output.csv"

    with open(out_filename, "w", encoding="utf-8", newline="") as file:
        writer = csv.DictWriter(file, delimiter="\t", fieldnames=sorted(list(keys)))
        writer.writeheader()
        writer.writerows(out_rows)
    

def main():
    path = "./data/"
    json_data = []
    for filename in [os.path.join(path, file) for file in os.listdir(path)]:
        if Path(filename).suffix != ".json": continue
        with open(filename, "r", encoding="utf-8") as file:
            json_data.append(json.load(file))

    get_all_umas(json_data)

if __name__ == "__main__":
    main()
