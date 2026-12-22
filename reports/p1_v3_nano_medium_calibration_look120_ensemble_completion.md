# Look 120 ensemble-parent completion

{
  "audit": {
    "schema_version": "fourgraph.p1_v3_look120_ensemble_completion_audit.v1",
    "task": "LOOK120_ENSEMBLE_PARENT_COMPLETION_AMENDMENT",
    "status": "PASS_LOOK120_ENSEMBLE_COMPLETION",
    "checks": {
      "exact_360_planned": true,
      "complete_360_normalized": true,
      "no_fit_errors": true,
      "parent_and_hybrid_outputs_present": true,
      "no_semantic_api_calls": true,
      "no_boss_bootstrap_reruns": true,
      "no_holdout_access": true,
      "no_look160_or_selection": true
    },
    "planned_new_fits": 360,
    "complete_new_fits": 360,
    "fit_errors": 0,
    "execution": {
      "planned": 360,
      "cached": 360,
      "executed": 0,
      "errors": 0
    },
    "hashes": {
      "config": "D964B2BA5FB77A03AF543B1B4D78D709CEF3B233DCD10C079CBAF735DCF7E171",
      "parents": {
        "ensemble_manifest": "473818F580189D7CA8B0D5D1E2C17BC01C2A4841E5C844D93609BA9FCDF6FFC9",
        "algorithm_manifest": "4444709F243050BF14D3B48E20D253286EEBF70958BD851533F6C28AA98A7B28",
        "existing_boss_execution": "7C1636030D7E7845AD05AF0354365CDA4411CBD79A9C993F85CFD61A50364595",
        "existing_boss_audit": "D6365AD47A4EEA0FB5D866530F19412856D83B2386884FE05A7C9FCBF31D4D34",
        "corrected_six_vote_groups": "1DB7A1F5F01C0DD2FFDE928657037781B6C48E66D4804E37487EB155D70C9D83",
        "alias_mapping_audit": "7B1DB3E68E2AE3B5A779ADD208A58C3BD9F014CFEF3B7B763FD728E18460B974",
        "exact_identities": "5957797094EE415FA898D82E3C5D660A1AB9323077BD1DA5E1A79D78F75E63F3",
        "tetrad_adapter": "6AF3D7C5F61EBEA09A450B58D079312BFABC7312E767B59693F8440E6FCFD6A5",
        "mmpc_adapter": "66EE296FEF1556C0C902AC1A2F7762BCF367FFB6042F2FF6CBB3034BC6CA89AB",
        "bootstrap_aggregator": "F71EB1B6BDED1BCCC1095A256A3DDCE4B9EE67DBB413E6733605F85E5366222A"
      },
      "parent_graphs": "FDEF9EF249A0B24B2E58FF98B5F8AC33ABA9AFF099B8B14E68A6C13C66C6E339",
      "hybrid_replay": "5D4D82CD77011A7EF5B0DB6679FAFB0F5079DB899CBCC800276C57442FB9EB4D",
      "metrics": "B016524CB560ED612FE8135A16F4A9FB8D49C251F43BB400A558BC7BCEB7402E"
    },
    "oracle_access": true,
    "holdout_access": false,
    "semantic_api_calls": 0,
    "single_bootstrap_reruns": 0,
    "selection_performed": false,
    "next_action": "review_parallel_hybrid_metrics_before_sequential_look_decision"
  },
  "metrics": {
    "conditions": {
      "C1": {
        "full": {
          "hybrid_meek_closure": {
            "candidate_edges": 670,
            "closure_propagated": 59,
            "correct": 196,
            "coverage": 0.33880597014925373,
            "false_adjacency_orientation_errors": 21,
            "precision": 0.8634361233480177,
            "published": 227,
            "semantic_selected": 0
          },
          "semantic_selected_only": {
            "candidate_edges": 670,
            "closure_propagated": 0,
            "correct": 168,
            "coverage": 0.2507462686567164,
            "false_adjacency_orientation_errors": 0,
            "precision": 1.0,
            "published": 168,
            "semantic_selected": 168
          }
        },
        "partial": {
          "hybrid_meek_closure": {
            "candidate_edges": 670,
            "closure_propagated": 75,
            "correct": 157,
            "coverage": 0.3,
            "false_adjacency_orientation_errors": 24,
            "precision": 0.7810945273631841,
            "published": 201,
            "semantic_selected": 0
          },
          "semantic_selected_only": {
            "candidate_edges": 670,
            "closure_propagated": 0,
            "correct": 126,
            "coverage": 0.1880597014925373,
            "false_adjacency_orientation_errors": 0,
            "precision": 1.0,
            "published": 126,
            "semantic_selected": 126
          }
        }
      },
      "C2": {
        "full": {
          "hybrid_meek_closure": {
            "candidate_edges": 712,
            "closure_propagated": 69,
            "correct": 199,
            "coverage": 0.3342696629213483,
            "false_adjacency_orientation_errors": 25,
            "precision": 0.8361344537815126,
            "published": 238,
            "semantic_selected": 0
          },
          "semantic_selected_only": {
            "candidate_edges": 712,
            "closure_propagated": 0,
            "correct": 169,
            "coverage": 0.23735955056179775,
            "false_adjacency_orientation_errors": 0,
            "precision": 1.0,
            "published": 169,
            "semantic_selected": 169
          }
        },
        "partial": {
          "hybrid_meek_closure": {
            "candidate_edges": 712,
            "closure_propagated": 81,
            "correct": 150,
            "coverage": 0.2794943820224719,
            "false_adjacency_orientation_errors": 25,
            "precision": 0.7537688442211056,
            "published": 199,
            "semantic_selected": 0
          },
          "semantic_selected_only": {
            "candidate_edges": 712,
            "closure_propagated": 0,
            "correct": 118,
            "coverage": 0.16573033707865167,
            "false_adjacency_orientation_errors": 0,
            "precision": 1.0,
            "published": 118,
            "semantic_selected": 118
          }
        }
      },
      "C3": {
        "full": {
          "hybrid_meek_closure": {
            "candidate_edges": 587,
            "closure_propagated": 40,
            "correct": 222,
            "coverage": 0.3969335604770017,
            "false_adjacency_orientation_errors": 6,
            "precision": 0.9527896995708155,
            "published": 233,
            "semantic_selected": 0
          },
          "semantic_selected_only": {
            "candidate_edges": 587,
            "closure_propagated": 0,
            "correct": 193,
            "coverage": 0.3287904599659284,
            "false_adjacency_orientation_errors": 0,
            "precision": 1.0,
            "published": 193,
            "semantic_selected": 193
          }
        },
        "partial": {
          "hybrid_meek_closure": {
            "candidate_edges": 587,
            "closure_propagated": 59,
            "correct": 166,
            "coverage": 0.3287904599659284,
            "false_adjacency_orientation_errors": 9,
            "precision": 0.8601036269430051,
            "published": 193,
            "semantic_selected": 0
          },
          "semantic_selected_only": {
            "candidate_edges": 587,
            "closure_propagated": 0,
            "correct": 134,
            "coverage": 0.2282793867120954,
            "false_adjacency_orientation_errors": 0,
            "precision": 1.0,
            "published": 134,
            "semantic_selected": 134
          }
        }
      },
      "C4": {
        "full": {
          "hybrid_meek_closure": {
            "candidate_edges": 629,
            "closure_propagated": 48,
            "correct": 220,
            "coverage": 0.3751987281399046,
            "false_adjacency_orientation_errors": 8,
            "precision": 0.9322033898305084,
            "published": 236,
            "semantic_selected": 0
          },
          "semantic_selected_only": {
            "candidate_edges": 629,
            "closure_propagated": 0,
            "correct": 188,
            "coverage": 0.2988871224165342,
            "false_adjacency_orientation_errors": 0,
            "precision": 1.0,
            "published": 188,
            "semantic_selected": 188
          }
        },
        "partial": {
          "hybrid_meek_closure": {
            "candidate_edges": 629,
            "closure_propagated": 65,
            "correct": 157,
            "coverage": 0.3004769475357711,
            "false_adjacency_orientation_errors": 10,
            "precision": 0.8306878306878307,
            "published": 189,
            "semantic_selected": 0
          },
          "semantic_selected_only": {
            "candidate_edges": 629,
            "closure_propagated": 0,
            "correct": 124,
            "coverage": 0.1971383147853736,
            "false_adjacency_orientation_errors": 0,
            "precision": 1.0,
            "published": 124,
            "semantic_selected": 124
          }
        }
      },
      "C5": {
        "full": {
          "hybrid_meek_closure": {
            "candidate_edges": 539,
            "closure_propagated": 36,
            "correct": 212,
            "coverage": 0.4174397031539889,
            "false_adjacency_orientation_errors": 7,
            "precision": 0.9422222222222222,
            "published": 225,
            "semantic_selected": 0
          },
          "semantic_selected_only": {
            "candidate_edges": 539,
            "closure_propagated": 0,
            "correct": 189,
            "coverage": 0.35064935064935066,
            "false_adjacency_orientation_errors": 0,
            "precision": 1.0,
            "published": 189,
            "semantic_selected": 189
          }
        },
        "partial": {
          "hybrid_meek_closure": {
            "candidate_edges": 539,
            "closure_propagated": 59,
            "correct": 162,
            "coverage": 0.3432282003710575,
            "false_adjacency_orientation_errors": 5,
            "precision": 0.8756756756756757,
            "published": 185,
            "semantic_selected": 0
          },
          "semantic_selected_only": {
            "candidate_edges": 539,
            "closure_propagated": 0,
            "correct": 126,
            "coverage": 0.23376623376623376,
            "false_adjacency_orientation_errors": 0,
            "precision": 1.0,
            "published": 126,
            "semantic_selected": 126
          }
        }
      },
      "C6": {
        "full": {
          "hybrid_meek_closure": {
            "candidate_edges": 571,
            "closure_propagated": 40,
            "correct": 207,
            "coverage": 0.38879159369527144,
            "false_adjacency_orientation_errors": 8,
            "precision": 0.9324324324324325,
            "published": 222,
            "semantic_selected": 0
          },
          "semantic_selected_only": {
            "candidate_edges": 571,
            "closure_propagated": 0,
            "correct": 182,
            "coverage": 0.318739054290718,
            "false_adjacency_orientation_errors": 0,
            "precision": 1.0,
            "published": 182,
            "semantic_selected": 182
          }
        },
        "partial": {
          "hybrid_meek_closure": {
            "candidate_edges": 571,
            "closure_propagated": 61,
            "correct": 151,
            "coverage": 0.30823117338003503,
            "false_adjacency_orientation_errors": 5,
            "precision": 0.8579545454545454,
            "published": 176,
            "semantic_selected": 0
          },
          "semantic_selected_only": {
            "candidate_edges": 571,
            "closure_propagated": 0,
            "correct": 115,
            "coverage": 0.20140105078809106,
            "false_adjacency_orientation_errors": 0,
            "precision": 1.0,
            "published": 115,
            "semantic_selected": 115
          }
        }
      },
      "primary_ensemble": {
        "full": {
          "hybrid_meek_closure": {
            "candidate_edges": 814,
            "closure_propagated": 69,
            "correct": 260,
            "coverage": 0.3525798525798526,
            "false_adjacency_orientation_errors": 2,
            "precision": 0.9059233449477352,
            "published": 287,
            "semantic_selected": 0
          },
          "semantic_selected_only": {
            "candidate_edges": 814,
            "closure_propagated": 0,
            "correct": 218,
            "coverage": 0.2678132678132678,
            "false_adjacency_orientation_errors": 0,
            "precision": 1.0,
            "published": 218,
            "semantic_selected": 218
          }
        },
        "partial": {
          "hybrid_meek_closure": {
            "candidate_edges": 814,
            "closure_propagated": 103,
            "correct": 189,
            "coverage": 0.3022113022113022,
            "false_adjacency_orientation_errors": 0,
            "precision": 0.7682926829268293,
            "published": 246,
            "semantic_selected": 0
          },
          "semantic_selected_only": {
            "candidate_edges": 814,
            "closure_propagated": 0,
            "correct": 143,
            "coverage": 0.17567567567567569,
            "false_adjacency_orientation_errors": 0,
            "precision": 1.0,
            "published": 143,
            "semantic_selected": 143
          }
        }
      },
      "single_boss": {
        "full": {
          "hybrid_meek_closure": {
            "candidate_edges": 483,
            "closure_propagated": 44,
            "correct": 226,
            "coverage": 0.5134575569358178,
            "false_adjacency_orientation_errors": 20,
            "precision": 0.9112903225806451,
            "published": 248,
            "semantic_selected": 0
          },
          "semantic_selected_only": {
            "candidate_edges": 483,
            "closure_propagated": 0,
            "correct": 204,
            "coverage": 0.422360248447205,
            "false_adjacency_orientation_errors": 0,
            "precision": 1.0,
            "published": 204,
            "semantic_selected": 204
          }
        },
        "partial": {
          "hybrid_meek_closure": {
            "candidate_edges": 483,
            "closure_propagated": 37,
            "correct": 152,
            "coverage": 0.3498964803312629,
            "false_adjacency_orientation_errors": 15,
            "precision": 0.8994082840236687,
            "published": 169,
            "semantic_selected": 0
          },
          "semantic_selected_only": {
            "candidate_edges": 483,
            "closure_propagated": 0,
            "correct": 132,
            "coverage": 0.2732919254658385,
            "false_adjacency_orientation_errors": 0,
            "precision": 1.0,
            "published": 132,
            "semantic_selected": 132
          }
        }
      }
    },
    "restrictions": {
      "boss_bootstrap_reruns": 0,
      "downstream_reasoner": false,
      "holdout_access": false,
      "interpretation": "supplementary_parallel_hybrid_diagnostic_not_primary_semantic_calibration_gate",
      "look_160": false,
      "semantic_api_calls": 0,
      "threshold_selection": false
    },
    "schema_version": "fourgraph.p1_v3_look120_ensemble_completion_metrics.v1",
    "status": "COMPLETED_SUPPLEMENTARY_PARALLEL_HYBRID_METRICS"
  }
}
