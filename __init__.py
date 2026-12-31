# Fix Track Numbers for MusicBrainz Picard — complete Picard 3 port.
# Original plugin copyright (C) 2017 Jonathan Bradley Whited.
# Modified for Picard 3 by Webbify, 2026-12-31.
# SPDX-License-Identifier: GPL-3.0-or-later
# This program is distributed WITHOUT ANY WARRANTY.
# See https://www.gnu.org/licenses/gpl-3.0.html for the license.

import re

from picard.plugin3.api import BaseAction, Cluster


class FixedTrack:

    def __init__(self, tracknumber=0, title=None, title_num1=0, title_num2=0):
        self.title = title
        self.title_num1 = title_num1
        self.title_num2 = title_num2
        self.tracknumber = tracknumber


class FixTrackNumsUsingTitles(BaseAction):
    TITLE = "Fix track numbers using titles"
    TITLE_REGEX = re.compile(r"[^\d\-]+")  # Only digits and '-' allowed

    def callback(self, objs):
        self.api.logger.debug('[FixTrackNumsUsingTitles]')

        for cluster in objs:
            if not isinstance(cluster, Cluster) or not cluster.files:
                continue

            files = tuple(cluster.files)
            tracks = []  # Sorted list of FixedTrack

            for i, f in enumerate(files):
                if not f or not f.metadata or 'title' not in f.metadata:
                    self.api.logger.debug('No file/metadata/title for [%i]' % (i))
                    continue

                track = FixedTrack(i + 1, f.metadata['title'])

                if not track.title:
                    self.api.logger.debug('No title for [%i]' % (i))
                    continue

                title_nums = self.TITLE_REGEX.sub('', track.title)
                dash_index = title_nums.find('-')

                if dash_index < 0:
                    self.api.logger.debug('No dash in [%i][%s]' % (i, title_nums))
                    continue

                try:
                    track.title_num1 = int(title_nums[:dash_index])
                    track.title_num2 = int(title_nums[dash_index + 1:])
                except ValueError:
                    self.api.logger.debug('Invalid ints in [%i][%s]' % (i, title_nums))
                    continue

                was_added = False

                if tracks:
                    for j, t in enumerate(tracks):
                        if was_added:
                            # Increment all track numbers above last added one
                            t.tracknumber += 1
                        # Don't do "<=" on title_num2 to preserve sequence
                        # - Case 1: "2-10" < "3-1"
                        # - Case 2: "2-1"  < "2-10"
                        elif ((track.title_num1 < t.title_num1) or
                              (track.title_num1 == t.title_num1 and
                               track.title_num2 < t.title_num2)):
                            # t.tracknumber will be updated in next loop cycle
                            track.tracknumber = t.tracknumber
                            tracks.insert(j, track)
                            was_added = True  # Don't break

                if not was_added:
                    tracks.append(track)

            # Let's build a dictionary of the new (fixed) track numbers
            new_tracks = {}

            for i, t in enumerate(tracks):
                # Assume title is unique
                new_tracks[t.title] = str(t.tracknumber)

            for i, f in enumerate(files):
                if not f or not f.metadata or 'title' not in f.metadata:
                    # Already logged
                    continue

                key = f.metadata['title']

                if not key:
                    # Already logged
                    continue
                if key not in new_tracks:
                    self.api.logger.debug('No new track for [%i][%s]' % (i, key))
                    continue

                new_track = new_tracks[key]

                self.api.logger.debug('Change [%s]=>[%s]' % (key, new_track))

                f.metadata['tracknumber'] = new_track
                f.update(signal=True)

            cluster.update()


class FixTrackNumsUsingSeq(BaseAction):
    TITLE = "Fix track numbers using sequence"

    def callback(self, objs):
        for cluster in objs:
            if not isinstance(cluster, Cluster) or not cluster.files:
                continue

            # Snapshot the same cluster.files order used by the original
            # plugin before updates can trigger changes in the view.
            for i, file in enumerate(tuple(cluster.files), start=1):
                if not file or not file.metadata:
                    self.api.logger.debug("No file/metadata for [%d]", i - 1)
                    continue
                file.metadata["tracknumber"] = str(i)
                # Picard 3 File.update computes changed state from the
                # pending metadata versus original metadata.
                file.update(signal=True)

            cluster.update()


def enable(api):
    # Picard 3 takes an action class rather than an action instance.
    api.register_cluster_action(FixTrackNumsUsingTitles)
    api.register_cluster_action(FixTrackNumsUsingSeq)
