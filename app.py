from flask import Flask, request, jsonify, render_template
from dotenv import load_dotenv
import os
import requests
import anthropic

load_dotenv()

anthropic_key = os.getenv("ANTHROPIC_API_KEY")
soccer_key = os.getenv("SOCCER_API_KEY")

app = Flask(__name__)




def get_standings(league_id, season=2024):
    url = "https://v3.football.api-sports.io/standings"
    headers = {"x-apisports-key": soccer_key}
    params = {
        "league": league_id,
        "season": season
    }
    response = requests.get(url, headers=headers, params=params)
    data = response.json()

    if response.status_code != 200:
        return {"error": f"Could not get standings for league '{league_id}'."}

    standings = data["response"][0]["league"]["standings"][0]

    result = []
    for team in standings:
        result.append({
            "rank": team["rank"],
            "team": team["team"]["name"],
            "points": team["points"],
            "goal_difference": team["goalsDiff"],
            "matches_played": team["all"]["played"],
            "wins": team["all"]["win"],
            "losses": team["all"]["lose"],
            "draws": team["all"]["draw"]
        })
    return result

def get_fixtures(league_id, team_id, season=2024):
    url = "https://v3.football.api-sports.io/fixtures"
    headers = {"x-apisports-key": soccer_key}
    params = {
        "league": league_id,
        "team": team_id,
        "season": season
    }
    response = requests.get(url, headers=headers, params=params)
    data = response.json()

    if response.status_code != 200:
        return {"error": f"Could not get fixtures."}

    fixtures = data["response"]

    result = []
    for fixture in fixtures:
        result.append({
            "date": fixture["fixture"]["date"],
            "home team": fixture["teams"]["home"]["name"],
            "away team": fixture["teams"]["away"]["name"],
            "home score": fixture["goals"]["home"],
            "away score": fixture["goals"]["away"],
            "status": fixture["fixture"]["status"]["short"]
        })
    return result



def get_player_stats(team_id, search, season=2024):
    url = "https://v3.football.api-sports.io/players"
    headers = {"x-apisports-key": soccer_key}
    params = {
        "team": team_id,
        "search": search,
        "season": season
    }
    response = requests.get(url, headers=headers, params=params)
    data = response.json()
    print(data) #REMOVE THIS AFTER DEBUGGING!

    if response.status_code != 200:
        return {"error": f"Could not get player stats."}

    player_stats = data["response"]

    result = []
    for player in player_stats:
        result.append({
            "name": player["player"]["name"],
            "goals": player["statistics"][0]["goals"]["total"],
            "assists": player["statistics"][0]["goals"]["assists"],
            "appearances": player["statistics"][0]["games"]["appearences"],
            "ratings": player["statistics"][0]["games"]["rating"],
            "yellow_cards": player["statistics"][0]["cards"]["yellow"],
            "red_cards": player["statistics"][0]["cards"]["red"]
        })
    return result



standings_tool_definition = {
    "name": "get_standings",
    "description": "Gets the current standings for the given league",
    "input_schema": {
        "type": "object",
        "properties": {
            "league_id": {
                "type": "integer",
                "description": "The league ID e.g. 39 for Premier League, 140 for La Liga, 135 for Serie A, 78 for Bundesliga"
            },
            "season": {
                "type": "integer",
                "description": "The season year e.g. 2024 or 2025"
            }
        },
        "required": ["league_id"]
    }
}




fixtures_tool_definition = {
    "name": "get_fixtures",
    "description": "Gets the current fixures for the given league or team",
    "input_schema": {
        "type": "object",
        "properties": {
            "league_id": {
                "type": "integer",
                "description": "The league ID e.g. 39 for Premier League, 140 for La Liga, 135 for Serie A, 78 for Bundesliga"
            },
            "team_id": {
                "type": "integer",
                "description": "The team ID e.g. 541 for Real Madrid, 529 for Barcelona, 157 for Bayern Munich, 50 for Manchester City, 66 for Aston Villa"
            },
            "season": {
                "type": "integer",
                "description": "The season year e.g. 2024 or 2025"
            }
        },
        "required": ["league_id"]
    }
}




player_stats_tool_definition = {
    "name": "get_player_stats",
    "description": "Gets the current stats for any given player",
    "input_schema": {
        "type": "object",
        "properties": {
            "search": {
                "type": "string",
                "description": "The player's name e.g. Jude Bellingham, Lamine Yamal, Michael Olise, Erling Haaland"
            },
            "team_id": {
                "type": "integer",
                "description": "The team ID e.g. 541 for Real Madrid, 529 for Barcelona, 157 for Bayern Munich, 50 for Manchester City, 66 for Aston Villa"
            },
            "season": {
                "type": "integer",
                "description": "The season year e.g. 2024 or 2025"
            }
        },
        "required": ["search" , "team_id"]
    }
}



def run_agent(user_question):
    client = anthropic.Anthropic(api_key=anthropic_key)
    messages = [{"role": "user", "content": user_question}]

    while True:
        response = client.messages.create(
            model="claude-sonnet-4-6",
            max_tokens=4096,
            tools=[standings_tool_definition, fixtures_tool_definition, player_stats_tool_definition],
            messages=messages
        )

        if response.stop_reason == "tool_use":
            tool_calls = [b for b in response.content if b.type == "tool_use"]
            messages.append({"role": "assistant", "content": response.content})

            tool_results = []
            for tool_call in tool_calls:
                if tool_call.name == "get_standings":
                    league_id = tool_call.input["league_id"]
                    season = tool_call.input.get("season", 2024)
                    standings_data = get_standings(league_id, season)
                    tool_results.append({
                        "type": "tool_result",
                        "tool_use_id": tool_call.id,
                        "content": str(standings_data)
                    })
                elif tool_call.name == "get_fixtures":
                    league_id = tool_call.input["league_id"]
                    team_id = tool_call.input.get("team_id")
                    season = tool_call.input.get("season", 2024)
                    fixtures_data = get_fixtures(league_id, team_id, season)
                    tool_results.append({
                        "type": "tool_result",
                        "tool_use_id": tool_call.id,
                        "content": str(fixtures_data)
                    })
                elif tool_call.name == "get_player_stats":
                    search = tool_call.input["search"]
                    team_id = tool_call.input.get("team_id")
                    season = tool_call.input.get("season", 2024)
                    player_stats_data = get_player_stats(team_id, search, season)

                    tool_results.append({
                        "type": "tool_result",
                        "tool_use_id": tool_call.id,
                        "content": str(player_stats_data)
                    })

            messages.append({"role": "user", "content": tool_results})

        else:
            return response.content[0].text




@app.route("/")
def index():
    return render_template("index.html")

@app.route("/standings", methods=["POST"])
def standings():
    data = request.get_json()
    question = data.get("question")
    result = run_agent(question)
    return jsonify({"result": result})

if __name__ == "__main__":
    app.run(debug=True)