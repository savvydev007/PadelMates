import database
import schemas
import utils


async def insert_anonymous_user_data(player_id, latitude, longitude):

    try:
        user_info = await database.get_player_user_mongodb_id(player_id=player_id)
        favorite_locations = []
        avg_of_level_assessment = 0.00
        user_mongo_id = ""
        if user_info:
            user_mongo_id = user_info.get("_id")
            favorite_locations = await database.get_all_favorite_centers_of_user(
                mongodb_id=user_info.get("_id")
            )

            last_21_reviews = (
                await database.get_players_level_assessment_for_anonymous_user_db(
                    user_email=user_info.get("email")
                )
            )

            no_of_total_reviews_last_21 = len(last_21_reviews)

            if no_of_total_reviews_last_21:
                sum_level_assessment = sum(
                    review.get("levelAsses", 0) for review in last_21_reviews
                )
                avg_of_level_assessment = (
                    sum_level_assessment / no_of_total_reviews_last_21
                )

        total_club_activities = 0
        total_players_activities = 0
        total_upcoming_club_activities = 0
        total_player_tournaments = 0
        total_club_activities_data = (
            await database.get_activities_count_for_anonymous_user_db(
                player_id=player_id, creator_type="clubs"
            )
        )

        if total_club_activities_data:
            total_club_activities = total_club_activities_data[0].get("count")

        total_upcoming_club_activities_data = (
            await database.get_activities_count_for_anonymous_user_db(
                player_id=player_id, creator_type="clubs", upcoming=True
            )
        )
        if total_upcoming_club_activities_data:
            total_upcoming_club_activities = total_upcoming_club_activities_data[0].get(
                "count"
            )

        total_players_activities_data = (
            await database.get_activities_count_for_anonymous_user_db(
                player_id=player_id, creator_type="players"
            )
        )

        if total_players_activities_data:
            total_players_activities = total_players_activities_data[0].get("count")

        total_player_tournaments_data = (
            await database.get_player_tournaments_count_for_anonymous_user_db(
                player_id=player_id, creator_type="clubs"
            )
        )

        if total_player_tournaments_data:
            total_player_tournaments = total_player_tournaments_data[0].get("count")

        anonymous_user_data_info = schemas.AnonymousUser(
            latitude=latitude,
            longitude=longitude,
            favorite_locations=favorite_locations,
            gender=user_info.get("gender") if user_info else None,
            ageRange=user_info.get("ageRange") if user_info else None,
            user_id=user_mongo_id,
            level_assessment=avg_of_level_assessment,
            total_club_activities=total_club_activities,
            total_upcoming_club_activities=total_upcoming_club_activities,
            total_player_activities=total_players_activities,
            total_player_tournaments=total_player_tournaments,
        )

        await database.insert_new_anonymous_user_data_db(anonymous_user_data_info)

    except Exception as e:
        utils.raise_exception(e=e)
